import { useState, useEffect, useRef, useCallback } from 'react'
import { Users, ArrowLeft, Copy, Search, Plus, Minus, RefreshCw, ShoppingBag } from 'lucide-react'

const money = value => `₹${Number(value || 0).toFixed(2)}`

export default function GroupOrdering({
  profile, token, inviteCode, active,
  onBack, onCheckout, onInviteUsed
}) {
  const [group, setGroup] = useState(null)
  const [mode, setMode] = useState(inviteCode ? 'join' : 'create')
  const [name, setName] = useState(profile.name || '')
  const [groupName, setGroupName] = useState('')
  const [budget, setBudget] = useState(profile.budget)
  const [invite, setInvite] = useState(inviteCode || '')
  const [shareLink, setShareLink] = useState('')
  const [query, setQuery] = useState('')
  const [restaurants, setRestaurants] = useState([])
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)

  const busyRef = useRef(false)
  const versionRef = useRef(0)

  const groupId = group?.group_id
  const groupStatus = group?.status

  const api = useCallback(async (path, method = 'GET', body) => {
    const response = await fetch(`/api/groups${path}`, {
      method,
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json'
      },
      ...(body ? { body: JSON.stringify(body) } : {})
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(
        typeof data.detail === 'string'
          ? data.detail
          : 'Request failed. Check your inputs.'
      )
    }

    return data
  }, [token])

  async function action(task) {
    if (busyRef.current) return

    busyRef.current = true
    versionRef.current += 1
    setBusy(true)
    setError('')
    setNotice('')

    try {
      await task()
    } catch (err) {
      setError(err.message)
    } finally {
      busyRef.current = false
      setBusy(false)
    }
  }

  async function createGroup(event) {
    event.preventDefault()

    await action(async () => {
      const data = await api('', 'POST', {
        name: groupName,
        display_name: name,
        budget: Number(budget)
      })

      setGroup(data)

      setShareLink(
        `${window.location.origin}/#group=${encodeURIComponent(data.invite_code)}`
      )
    })
  }

  async function joinGroup(event) {
    event.preventDefault()

    await action(async () => {
      let code = invite.trim()

      if (code.includes('#group=')) {
        code = decodeURIComponent(code.split('#group=')[1])
      }

      const data = await api('/join', 'POST', {
        display_name: name,
        invite_code: code
      })

      setGroup(data)
      setInvite('')
      onInviteUsed?.()
    })
  }

  useEffect(() => {
    if (!active || !groupId || groupStatus !== 'OPEN') return

    let stopped = false

    api(`/${groupId}/catalog`)
      .then(data => {
        if (!stopped) setRestaurants(data.restaurants)
      })
      .catch(err => {
        if (!stopped) setError(err.message)
      })

    async function poll() {
      if (busyRef.current) return

      const version = versionRef.current

      try {
        const data = await api(`/${groupId}`)

        if (
          !stopped &&
          !busyRef.current &&
          version === versionRef.current
        ) {
          setGroup(data)
        }
      } catch {
        // Manual refresh remains available.
      }
    }

    const timer = setInterval(poll, 5000)

    return () => {
      stopped = true
      clearInterval(timer)
    }
  }, [active, groupId, groupStatus, api])

  async function search(event) {
    event.preventDefault()

    await action(async () => {
      const data = await api(
        `/${groupId}/catalog?query=${encodeURIComponent(query)}`
      )
      setRestaurants(data.restaurants)
    })
  }

  async function refresh() {
    await action(async () => {
      setGroup(await api(`/${groupId}`))
    })
  }

  async function setQuantity(dishId, quantity) {
    await action(async () => {
      const data = await api(`/${groupId}/items`, 'PUT', {
        dish_id: dishId,
        quantity
      })
      setGroup(data)
    })
  }

  async function transfer() {
    await action(async () => {
      const data = await api(`/${groupId}/transfer`, 'POST')

      setGroup(previous => ({
        ...previous,
        status: 'TRANSFERRED'
      }))

      setNotice(data.message)
      onCheckout()
    })
  }

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(shareLink)
      setNotice('Invitation link copied!')
    } catch {
      setNotice('Select and copy the invitation link manually.')
    }
  }

  const mine = dishId => group?.items.find(
    item => item.is_mine && item.dish_id === dishId
  )?.quantity || 0

  const inputClass = 'w-full rounded-xl border border-stone-300 px-4 py-3 outline-none focus:ring-2 focus:ring-orange-300'
  const primary = 'rounded-xl bg-orange-600 px-5 py-3 font-semibold text-white hover:bg-orange-700 disabled:opacity-50'
  const secondary = 'rounded-xl border border-stone-200 bg-white px-4 py-2 font-medium hover:bg-stone-50 disabled:opacity-50'

  return (
    <main className="min-h-screen bg-stone-50 text-stone-900">

      <header className="border-b border-stone-200 bg-white px-5 py-4">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="rounded-xl bg-orange-100 p-3 text-orange-600">
              <Users size={24} />
            </span>
            <div>
              <h1 className="text-xl font-bold">Twiggy Genie Groups</h1>
              <p className="text-sm text-stone-500">
                Order together, safely.
              </p>
            </div>
          </div>
          <button onClick={onBack} className={secondary}>
            <ArrowLeft size={16} className="mr-1 inline" />
            Back to Genie
          </button>
        </div>
      </header>

      <div className="mx-auto max-w-6xl p-4 md:p-8">

        {error && (
          <p role="alert" className="mb-4 rounded-xl bg-red-50 p-4 text-red-700">
            {error}
          </p>
        )}

        {notice && (
          <p role="status" className="mb-4 rounded-xl bg-green-50 p-4 text-green-700">
            {notice}
          </p>
        )}

        {!group ? (
          <div className="mx-auto max-w-lg rounded-3xl border border-stone-200 bg-white p-6 shadow-sm">

            <h2 className="mb-2 text-2xl font-bold">
              Meals are better together.
            </h2>

            <p className="mb-5 text-sm text-stone-500">
              Create a group or join your friends using an invitation.
            </p>

            <div className="mb-5 grid grid-cols-2 gap-2">
              <button onClick={() => setMode('create')}
                className={mode === 'create' ? primary : secondary}>
                Create group
              </button>
              <button onClick={() => setMode('join')}
                className={mode === 'join' ? primary : secondary}>
                Join group
              </button>
            </div>

            <form onSubmit={mode === 'create' ? createGroup : joinGroup}
              className="space-y-4">

              <label className="block text-sm font-medium">
                Display name
                <input className={`${inputClass} mt-1`}
                  value={name} maxLength={60} required
                  onChange={e => setName(e.target.value)} />
              </label>

              {mode === 'create' && (
                <label className="block text-sm font-medium">
                  Group name
                  <input
                    className={`${inputClass} mt-1`}
                    placeholder="e.g. Friday Food Party"
                    value={groupName}
                    maxLength={100}
                    required
                    onChange={e => setGroupName(e.target.value)}
                  />
                </label>
              )}

              {mode === 'create' ? (
                <label className="block text-sm font-medium">
                  Shared budget (INR)
                  <input type="number" min="1" max={profile.budget}
                    step="0.01" required
                    className={`${inputClass} mt-1`}
                    value={budget}
                    onChange={e => setBudget(e.target.value)} />
                  <span className="mt-1 block text-xs text-stone-500">
                    Profile budget: {money(profile.budget)}
                  </span>
                </label>
              ) : (
                <label className="block text-sm font-medium">
                  Invitation link or code
                  <input required className={`${inputClass} mt-1`}
                    value={invite}
                    onChange={e => setInvite(e.target.value)} />
                </label>
              )}

              <button disabled={busy} className={`${primary} w-full`}>
                {busy ? 'Please wait...' : mode === 'create'
                  ? 'Create group order' : 'Join group'}
              </button>
            </form>
          </div>
        ) : (
          <>
            <section className="mb-6 rounded-3xl border border-orange-200 bg-orange-50 p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-2xl font-bold">
                    {group.name || 'Group order'}
                  </h2>
                  <p className="text-sm text-stone-600">
                    {group.city} ? {group.members.length} {group.members.length === 1 ? 'member' : 'members'} · {group.status}
                  </p>
                </div>
                <button disabled={busy} onClick={refresh} className={secondary}>
                  <RefreshCw size={16} className="mr-1 inline" />
                  Refresh
                </button>
              </div>

              {shareLink && group.status === 'OPEN' && (
                <div className="mt-4 flex flex-col gap-2 sm:flex-row">
                  <input readOnly value={shareLink}
                    aria-label="Invitation link"
                    className={`${inputClass} bg-white`}
                    onFocus={e => e.target.select()} />
                  <button onClick={copyLink} className={primary}>
                    <Copy size={16} className="mr-1 inline" />
                    Share link
                  </button>
                </div>
              )}

              <div className="mt-4 flex flex-wrap gap-2">
                {group.members.map((member, index) => (
                  <span key={index}
                    className="rounded-full border border-orange-200 bg-white px-3 py-2 text-sm">
                    {member.name}
                    {member.is_me ? ' (You)' : ''}
                    {member.is_host ? ' · Host' : ''}
                  </span>
                ))}
              </div>

              <p className="mt-3 text-xs text-stone-600">
                Invitation expires at {new Date(group.expires_at).toLocaleString()}.
                Group selections are checked against the member and host profiles.
              </p>
            </section>

            <div className="grid gap-6 lg:grid-cols-3">

              <section className="lg:col-span-2">

                <h2 className="mb-4 text-xl font-bold">Discover dishes</h2>

                {group.status === 'OPEN' ? (
                  <>
                    <form onSubmit={search} className="mb-4 flex gap-2">
                      <input className={inputClass}
                        placeholder="Search dishes or restaurants"
                        value={query}
                        onChange={e => setQuery(e.target.value)} />
                      <button disabled={busy} className={primary} aria-label="Search">
                        <Search size={20} />
                      </button>
                    </form>

                    {restaurants.length === 0 && (
                      <p className="rounded-2xl bg-white p-5 text-stone-500">
                        No matching dishes returned. Try another search.
                      </p>
                    )}

                    <div className="space-y-4">
                      {restaurants.map(restaurant => (
                        <div key={restaurant.restaurant_id}
                          className="rounded-2xl border border-stone-200 bg-white p-4">

                          <h3 className="mb-3 font-bold">{restaurant.name}</h3>

                          {restaurant.matching_dishes.map(dish => (
                            <div key={dish.dish_id}
                              className="flex items-center justify-between gap-3 border-t border-stone-100 py-3">

                              <div>
                                <p className="font-semibold">{dish.name}</p>
                                <p className="text-sm text-stone-500">
                                  {money(dish.price)} · {dish.eta_minutes ?? 'Unknown'} min
                                </p>
                              </div>

                              <button disabled={busy || mine(dish.dish_id) >= 20}
                                className={secondary}
                                onClick={() => setQuantity(
                                  dish.dish_id, mine(dish.dish_id) + 1
                                )}>
                                <Plus className="inline" size={16} />
                                Add
                              </button>

                            </div>
                          ))}
                        </div>
                      ))}
                    </div>
                  </>
                ) : (
                  <p className="rounded-2xl bg-white p-5">
                    This group no longer accepts changes.
                  </p>
                )}
              </section>

              <aside className="h-fit rounded-3xl border border-stone-200 bg-white p-5">

                <h2 className="mb-4 flex items-center gap-2 text-xl font-bold">
                  <ShoppingBag className="text-orange-600" />
                  Shared cart
                </h2>

                {group.items.length === 0 && (
                  <p className="py-5 text-sm text-stone-500">
                    Waiting for everyone to add their dishes.
                  </p>
                )}

                {group.items.map((item, index) => (
                  <div key={index} className="border-b border-stone-100 py-3">
                    <p className="font-semibold">{item.name}</p>
                    <p className="text-sm text-stone-500">
                      {item.member_name}{item.is_mine ? ' (You)' : ''}
                    </p>

                    <div className="mt-2 flex items-center justify-between">
                      <span>{money(item.total_price)}</span>

                      {item.is_mine && group.status === 'OPEN' ? (
                        <div className="flex items-center gap-2">
                          <button disabled={busy} className={secondary}
                            aria-label="Decrease quantity"
                            onClick={() => setQuantity(
                              item.dish_id, item.quantity - 1
                            )}>
                            <Minus size={14} />
                          </button>

                          <span>{item.quantity}</span>

                          <button disabled={busy || item.quantity >= 20}
                            className={secondary}
                            aria-label="Increase quantity"
                            onClick={() => setQuantity(
                              item.dish_id, item.quantity + 1
                            )}>
                            <Plus size={14} />
                          </button>
                        </div>
                      ) : (
                        <span>Qty: {item.quantity}</span>
                      )}
                    </div>
                  </div>
                ))}

                <div className="mt-5 space-y-2 text-sm">
                  {[
                    ['Subtotal', group.subtotal],
                    ['Delivery fee', group.delivery_fee],
                    ['Shared budget', group.budget],
                    ['Remaining', group.remaining_budget]
                  ].map(([label, value]) => (
                    <div key={label} className="flex justify-between">
                      <span className="text-stone-500">{label}</span>
                      <span>{money(value)}</span>
                    </div>
                  ))}

                  <div className="flex justify-between border-t pt-3 text-lg font-bold">
                    <span>Total</span>
                    <span>{money(group.total)}</span>
                  </div>
                </div>

                {group.is_host && group.status === 'OPEN' && (
                  <>
                    <button disabled={busy || !group.items.length}
                      onClick={transfer}
                      className={`${primary} mt-5 w-full`}>
                      Continue to checkout
                    </button>

                    <p className="mt-2 text-xs text-stone-500">
                      Transfers selections into your empty personal cart.
                      Review and confirm before ordering.
                    </p>
                  </>
                )}

                {!group.is_host && (
                  <p className="mt-4 rounded-xl bg-stone-100 p-3 text-sm">
                    Only the host can continue to checkout.
                  </p>
                )}

                {group.status === 'TRANSFERRED' && (
                  <p className="mt-4 rounded-xl bg-green-50 p-3 text-green-700">
                    Transferred to host cart. Final order confirmation is separate.
                  </p>
                )}

              </aside>
            </div>
          </>
        )}
      </div>
    </main>
  )
}
