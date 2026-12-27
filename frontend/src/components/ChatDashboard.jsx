import VoiceControls from './VoiceControls'
import ProfileEditor from './ProfileEditor'

import { useState, useRef, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import {
  Utensils, Sparkles, Send, MapPin, Leaf,
  ShieldCheck, ShoppingBag, Activity,
  LoaderCircle, LogOut, CheckCircle, XCircle
} from 'lucide-react'

const dietLabels = {
  veg: 'Vegetarian',
  nonveg: 'Non-vegetarian',
  eggetarian: 'Eggetarian',
  jain: 'Jain'
}


function getSuggestions() {

  const hour = Number(
    new Intl.DateTimeFormat('en-IN', {
      timeZone: 'Asia/Kolkata',
      hour: 'numeric',
      hourCycle: 'h23'
    }).format(new Date())
  )

  let meal

  if (hour >= 5 && hour < 11) {

    meal = [
      'Morning',
      'Breakfast picks',
      'Recommend breakfast matching my preferences and budget. Do not add anything yet.'
    ]

  } else if (hour >= 11 && hour < 16) {

    meal = [
      'Lunch',
      'Lunch recommendations',
      'Recommend lunch matching my preferences and budget. Do not add anything yet.'
    ]

  } else if (hour >= 16 && hour < 19) {

    meal = [
      'Snack',
      'Evening snacks',
      'Recommend evening snacks matching my preferences and budget. Do not add anything yet.'
    ]

  } else if (hour >= 19 && hour < 23) {

    meal = [
      'Dinner',
      'Dinner recommendations',
      'Recommend dinner matching my preferences and budget. Do not add anything yet.'
    ]

  } else {

    meal = [
      'Night',
      'Late-night bites',
      'Recommend light food from open restaurants matching my preferences and budget. Do not add anything yet.'
    ]

  }

  const icons = {
    Morning: '??',
    Lunch: '??',
    Snack: '?',
    Dinner: '??',
    Night: '??'
  }

  meal[0] = icons[meal[0]]

  return [
    meal,
    ['???', 'Something spicy', 'Find something spicy within my budget'],
    ['?', 'Quick delivery', 'Find food that arrives within 30 minutes'],
    ['??', 'Personalized meals', 'Recommend dishes matching my preferences']
  ]

}


const money = value =>
  value == null ? '—' : Number(value).toLocaleString('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2
  })

function PriceRow({ label, value, bold = false }) {
  return (
    <div className={`flex justify-between gap-3 ${
      bold ? 'font-bold text-stone-900 text-base' : 'text-sm text-stone-500'
    }`}>
      <span>{label}</span>
      <span>{money(value)}</span>
    </div>
  )
}

function OrderPreview({ data, active, loading, sendMessage }) {
  return (
    <div className="mt-4 overflow-hidden rounded-2xl border border-orange-200 bg-white">

      <div className="bg-orange-50 p-4 flex items-center gap-3">
        <ShoppingBag className="text-orange-600" size={22} />
        <div>
          <h3 className="font-bold text-stone-900">Order summary</h3>
          <p className="text-xs text-stone-500">
            Awaiting your confirmation
          </p>
        </div>
      </div>

      <div className="p-4 space-y-3">

        {(data.items || []).map((item, index) => (
          <div key={index} className="flex justify-between gap-3 text-sm">
            <span>
              {item.dish_name || item.name} × {item.quantity}
            </span>
            <span className="font-semibold">
              {money(item.total_price)}
            </span>
          </div>
        ))}

        <hr className="border-stone-100" />

        <PriceRow label="Subtotal" value={data.subtotal} />
        <PriceRow label="Delivery" value={data.delivery_fee} />
        <PriceRow label="Total" value={data.total} bold />

        {data.eta_minutes != null && (
          <div className="rounded-xl bg-stone-100 p-3 text-sm">
            🛵 Estimated delivery: <strong>{data.eta_minutes} minutes</strong>
          </div>
        )}

        {data.requires_extra_confirmation && (
          <p className="text-xs text-amber-700">
            This high-value order requires additional confirmation.
          </p>
        )}

        {active && (
          <div className="grid grid-cols-2 gap-2 pt-2">
            <button
              disabled={loading}
              onClick={() => sendMessage('yes')}
              className="rounded-xl bg-orange-600 p-3 text-sm font-bold text-white hover:bg-orange-700 disabled:opacity-50"
            >
              Confirm order
            </button>

            <button
              disabled={loading}
              onClick={() => sendMessage('no')}
              className="rounded-xl border border-stone-200 p-3 text-sm font-medium hover:bg-stone-50 disabled:opacity-50"
            >
              Not now
            </button>
          </div>
        )}

        <p className="text-xs text-stone-400">
          Simulated order · No real payment
        </p>

      </div>
    </div>
  )
}

function OrderStatus({ data, loading, sendMessage, active }) {
  const stages = [
    'PLACED',
    'ACCEPTED',
    'PREPARING',
    'OUT_FOR_DELIVERY',
    'DELIVERED'
  ]

  const current = stages.indexOf(data.status)
  const cancelled = data.status === 'CANCELLED'

  return (
    <div className="mt-4 rounded-2xl border border-stone-200 bg-white p-4">

      <div className="flex items-center gap-2 mb-3">
        {cancelled
          ? <XCircle size={20} className="text-red-600" />
          : <CheckCircle size={20} className="text-green-600" />
        }

        <h3 className="font-bold">
          {cancelled ? 'Order cancelled' : 'Order status'}
        </h3>
      </div>

      <span className={`inline-block rounded-full px-3 py-1 text-xs font-bold ${
        cancelled
          ? 'bg-red-50 text-red-700'
          : 'bg-green-50 text-green-700'
      }`}>
        {(data.status || 'Unknown').replaceAll('_', ' ')}
      </span>

      {!cancelled && current >= 0 && (
        <div className="space-y-3 my-5">
          {stages.map((stage, index) => (
            <div key={stage} className="flex items-center gap-3 text-xs">
              <div className={`h-3 w-3 rounded-full ${
                index <= current ? 'bg-green-500' : 'bg-stone-200'
              }`} />
              <span className={index <= current
                ? 'font-semibold text-stone-800'
                : 'text-stone-400'
              }>
                {stage.replaceAll('_', ' ')}
              </span>
            </div>
          ))}
        </div>
      )}

      {data.total != null && <PriceRow label="Total" value={data.total} />}

      {!cancelled && data.eta_minutes != null && (
        <p className="mt-2 text-sm text-stone-500">
          Estimated delivery: {data.eta_minutes} minutes
        </p>
      )}

      {data.order_id && (
        <p className="mt-3 text-xs break-all text-stone-400">
          Order ID: {data.order_id}
        </p>
      )}

      {active && !cancelled && data.order_id && (
        <button
          disabled={loading}
          onClick={() => sendMessage(`Track order ${data.order_id}`)}
          className="mt-4 w-full rounded-xl bg-stone-900 py-3 text-sm font-semibold text-white disabled:opacity-50"
        >
          Refresh order status
        </button>
      )}

      <p className="text-xs text-stone-400 mt-3">Simulated delivery</p>
    </div>
  )
}


function DishChoice({ dish, restaurant, loading, sendMessage }) {

  const [quantity, setQuantity] = useState(1)

  return (
    <div className="rounded-2xl border border-stone-200 bg-white p-4 space-y-3">

      <div>
        <p className="font-bold text-stone-900">
          {dish.name}
        </p>

        <p className="text-xs text-stone-500 mt-1">
          {restaurant}
        </p>

        <div className="flex flex-wrap gap-2 mt-2">
          {dish.veg_type && (
            <span className="rounded-full bg-stone-100 text-stone-700 px-2 py-1 text-[11px]">
              {dish.veg_type}
            </span>
          )}

          {dish.rating != null && (
            <span className="rounded-full bg-amber-50 text-amber-800 px-2 py-1 text-[11px]">
              Rating: {dish.rating}
            </span>
          )}

          {dish.eta_minutes != null && (
            <span className="rounded-full bg-stone-100 px-2 py-1 text-[11px]">
              ETA: {dish.eta_minutes} min
            </span>
          )}
        </div>
      </div>

      <div className="flex items-center justify-between">
        <span className="font-bold text-orange-600">
          {money(dish.price)}
        </span>
        <span className="text-xs text-stone-400">
          Per item
        </span>
      </div>

      <div className="flex flex-wrap items-center gap-2">

        <div className="flex items-center border border-orange-200 rounded-xl">

          <button
            type="button"
            aria-label="Decrease quantity"
            disabled={loading || quantity <= 1}
            onClick={() => setQuantity(q => q - 1)}
            className="px-3 py-2 text-orange-600 disabled:opacity-30"
          >
            -
          </button>

          <span className="px-2 font-semibold">
            {quantity}
          </span>

          <button
            type="button"
            aria-label="Increase quantity"
            disabled={loading || quantity >= 10}
            onClick={() => setQuantity(q => q + 1)}
            className="px-3 py-2 text-orange-600 disabled:opacity-30"
          >
            +
          </button>

        </div>

        <button
          type="button"
          disabled={loading}
          onClick={() => sendMessage(
            `Add ${quantity} of dish ID ${dish.dish_id} (${dish.name}) from ${restaurant} to my cart only. Do not place the order.`
          )}
          className="flex-1 rounded-xl bg-orange-600 text-white px-3 py-3 text-xs font-bold hover:bg-orange-700 disabled:opacity-50"
        >
          Add to cart
        </button>

      </div>

    </div>
  )
}


function DishChoices({ calls, reply, loading, sendMessage }) {

  const mentioned = (reply || "").toLowerCase()
  const choices = new Map()

  for (const call of calls || []) {

    if (call.tool !== "get_menu" || !call.success) continue

    const menu = call.result

    if (!menu || !Array.isArray(menu.dishes)) continue

    for (const dish of menu.dishes) {

      if (
        dish.dish_id &&
        dish.name &&
        dish.price != null &&
        mentioned.includes(dish.name.toLowerCase())
      ) {
        choices.set(dish.dish_id, {
          dish,
          restaurant: menu.restaurant_name || menu.restaurant_id
        })
      }
    }
  }

  const items = [...choices.values()]

  if (!items.length) return null

  return (
    <div className="mt-4 space-y-3">

      <p className="text-sm font-semibold">
        Matching menu items
      </p>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">

        {items.map(({ dish, restaurant }) => (
          <DishChoice
            key={dish.dish_id}
            dish={dish}
            restaurant={restaurant}
            loading={loading}
            sendMessage={sendMessage}
          />
        ))}

      </div>

      <p className="text-xs text-stone-500">
        Prices are from the menu. Final charges and suitability
        are checked when adding items and previewing the order.
      </p>

    </div>
  )
}

function ChatDashboard({ profile: initialProfile, token, onLogout, onGroup }) {

  const [profile, setProfile] = useState(initialProfile)
  const suggestions = getSuggestions()

  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [activePanel, setActivePanel] = useState('chat')
  const [loading, setLoading] = useState(false)
  const [toolCalls, setToolCalls] = useState([])
  const [metrics, setMetrics] = useState(null)
  const [cart, setCart] = useState(null)
  const [cartError, setCartError] = useState(false)

  const bottomRef = useRef(null)
  const busyRef = useRef(false)

  useEffect(() => {
    const container = bottomRef.current?.parentElement
    if (container) {
      container.scrollTop = messages.length
        ? container.scrollHeight
        : 0
    }
  }, [messages, loading, activePanel])

  useEffect(() => {
    let active = true

    fetch('/api/cart', {
      headers: { Authorization: `Bearer ${token}` }
    })
      .then(response => {
        if (!response.ok) throw new Error('Cart unavailable')
        return response.json()
      })
      .then(data => {
        if (active) {
          setCart(data)
          setCartError(false)
        }
      })
      .catch(() => {
        if (active) setCartError(true)
      })

    return () => { active = false }
  }, [token])

  async function refreshCart() {
    try {
      const response = await fetch('/api/cart', {
        headers: { Authorization: `Bearer ${token}` }
      })

      if (!response.ok) throw new Error('Cart unavailable')

      setCart(await response.json())
      setCartError(false)
    } catch {
      setCartError(true)
    }
  }

  async function sendMessage(text) {
    const message = text.trim()

    if (!message || busyRef.current) return

    busyRef.current = true
    setActivePanel('chat')
    setInput('')
    setLoading(true)

    setMessages(previous => [
      ...previous,
      { role: 'user', content: message }
    ])

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({ message })
      })

      if (!response.ok) {
        throw new Error(
          'The assistant is temporarily unavailable. Check your cart or order status before retrying.'
        )
      }

      const data = await response.json()
      const calls = data.tool_calls || []

      setMessages(previous => [
        ...previous,
        {
          role: 'assistant',
          content: data.reply || 'No response received.',
          calls
        }
      ])

      setToolCalls(previous => [...previous, ...calls].slice(-30))
      setMetrics(data.metrics || null)

    } catch (error) {

      setMessages(previous => [
        ...previous,
        {
          role: 'assistant',
          content: error.message,
          calls: []
        }
      ])

    } finally {
      await refreshCart()
      setLoading(false)
      busyRef.current = false
    }
  }

  const remaining = cart?.remaining_budget
  const budget = Number(profile.budget)

  const budgetUsed = budget > 0 && remaining != null
    ? Math.min(100, Math.max(0, ((budget - remaining) / budget) * 100))
    : 0

  return (
    <div className="h-[100dvh] flex flex-col overflow-hidden bg-[#f8f6f1] text-stone-900">

      {/* HEADER */}

      <header className="shrink-0 flex items-center justify-between gap-3 px-3 sm:px-5 py-3 bg-white border-b border-stone-200">

        <div className="flex items-center gap-3">
          <div className="rounded-2xl bg-orange-600 text-white p-3">
            <Utensils size={24} />
          </div>

          <div>
            <h1 className="text-xl sm:text-2xl font-bold tracking-tight">
              Twiggy<span className="text-orange-600">Genie</span>
            </h1>
            <p className="text-xs text-stone-500">
              Your conversational food assistant
            </p>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <span className="hidden lg:flex items-center gap-2 rounded-full bg-green-50 text-green-700 px-3 py-2 text-xs font-semibold">
            <ShieldCheck size={15} />
            Profile protection enabled
          </span>

          <button
            type="button"
            onClick={onGroup}
            disabled={loading}
            className="rounded-xl border border-orange-200 bg-orange-50 px-3 py-2 text-xs font-semibold text-orange-700 hover:bg-orange-100 disabled:opacity-50"
          >Group order</button>
          <button
            onClick={onLogout}
            disabled={loading}
            className="flex items-center gap-2 text-sm text-stone-500 hover:text-orange-600 disabled:opacity-50"
          >
            <LogOut size={17} />
            Exit
          </button>
        </div>

      </header>

      <nav className="xl:hidden shrink-0 flex gap-2 p-2 bg-white border-b border-stone-200">
        {[
          ['chat', 'Chat', Sparkles],
          ['cart', 'Cart', ShoppingBag],
          ['profile', 'Profile', Leaf]
        ].map(([panel, label, Icon]) => (
          <button
            key={panel}
            onClick={() => setActivePanel(panel)}
            aria-pressed={activePanel === panel}
            className={`flex-1 flex items-center justify-center gap-2 rounded-xl py-3 text-sm font-semibold ${
              panel === 'chat' ? 'md:hidden' : ''
            } ${
              activePanel === panel ||
              (panel === 'cart' && activePanel === 'chat')
                ? 'bg-orange-100 text-orange-700'
                : 'text-stone-500'
            }`}
          >
            <Icon size={18} />
            {label}
          </button>
        ))}
      </nav>

      <div className="flex-1 min-h-0 grid grid-rows-[minmax(0,1fr)] grid-cols-1 md:grid-cols-[minmax(0,1fr)_280px] xl:grid-cols-[230px_minmax(0,1fr)_310px] gap-2 md:gap-4 p-2 md:p-4">

        {/* USER PROFILE */}

        <aside className={`${
          activePanel === 'profile' ? 'block' : 'hidden'
        } xl:block order-2 xl:order-1 min-h-0 overflow-y-auto rounded-3xl bg-white border border-stone-200 p-5`}>

          <h2 className="font-bold text-lg mb-5">Your profile</h2>

          {profile.email && (
            <ProfileEditor
              profile={profile}
              token={token}
              disabled={loading}
              onSaved={updated => {
                setProfile(updated)
                setCart(previous => previous ? {
                  ...previous,
                  budget: updated.budget,
                  remaining_budget: updated.budget - previous.total
                } : previous)
              }}
            />
          )}



          <div className="space-y-4 text-sm">

            <div className="flex items-center gap-3">
              <MapPin size={19} className="text-orange-600" />
              <div>
                <p className="text-xs text-stone-400">Delivery city</p>
                <p className="font-semibold">{profile.city}</p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <Leaf size={19} className="text-green-600" />
              <div>
                <p className="text-xs text-stone-400">Dietary preference</p>
                <p className="font-semibold">
                  {dietLabels[profile.diet] || profile.diet}
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <ShieldCheck size={19} className="text-orange-600 shrink-0" />
              <div>
                <p className="text-xs text-stone-400">Allergen restrictions</p>
                <div className="flex flex-wrap gap-1 mt-1">
                  {(profile.allergens || []).length > 0
                    ? profile.allergens.map(allergen => (
                      <span key={allergen} className="rounded-full bg-orange-50 text-orange-700 text-xs px-2 py-1">
                        {allergen.replaceAll('_', ' ')}
                      </span>
                    ))
                    : <span>No listed allergies</span>
                  }
                </div>
              </div>
            </div>

          </div>

          <hr className="my-6 border-stone-100" />

          <p className="text-sm font-medium text-stone-500">Order budget</p>

          <p className="text-3xl font-bold mt-2">
            {money(budget)}
          </p>

          <div className="mt-4 h-2.5 rounded-full bg-stone-100 overflow-hidden">
            <div
              className="h-full rounded-full bg-orange-600 transition-all duration-500"
              style={{ width: `${budgetUsed}%` }}
            />
          </div>

          <p className="mt-3 text-sm text-stone-500">
            {cartError || remaining == null
              ? 'Balance unavailable'
              : `${money(remaining)} remaining`
            }
          </p>

          <div className="mt-6 rounded-2xl bg-green-50 p-4">
            <ShieldCheck size={23} className="text-green-700 mb-2" />
            <p className="text-sm font-bold text-green-800">
              Safety by design
            </p>
            <p className="text-xs text-green-800 mt-2 leading-relaxed">
              Backend checks enforce dietary restrictions,
              listed allergens, budgets and order confirmation.
            </p>
          </div>

          <p className="mt-3 text-xs text-stone-400">
            Allergen checks use dataset information.
            Cross-contamination cannot be guaranteed against.
          </p>

        </aside>

        {/* AI CONVERSATION */}

        <main className={`${
          activePanel === 'chat' ? 'flex' : 'hidden'
        } md:flex order-1 xl:order-2 min-w-0 min-h-0 flex-col bg-white border border-stone-200 rounded-2xl md:rounded-3xl overflow-hidden`}>

          <div className="flex items-center justify-between border-b border-stone-100 px-5 py-4">
            <div className="flex items-center gap-3">
              <div className="bg-orange-100 text-orange-600 rounded-xl p-2">
                <Sparkles size={21} />
              </div>
              <div>
                <h2 className="font-bold">Genie assistant</h2>
                <p className="text-xs text-stone-500">Gemini + MCP</p>
              </div>
            </div>
          </div>

          <div className="flex-1 min-h-0 overflow-y-auto p-4 md:p-6" aria-live="polite">

            {messages.length === 0 && (
              <div className="max-w-xl mx-auto py-3 md:py-6">

                <div className="inline-flex rounded-3xl bg-orange-100 text-orange-600 p-5">
                  <Sparkles size={34} />
                </div>

                <h2 className="text-2xl md:text-4xl font-bold tracking-tight mt-4">
                  Hungry?<br />
                  <span className="text-orange-600">Just ask Genie.</span>
                </h2>

                <p className="text-stone-500 mt-3 text-sm leading-relaxed">
                  Discover meals that match your taste, dietary preferences,
                  budget and delivery needs.
                </p>

                <div className="grid grid-cols-2 gap-2 md:gap-3 mt-5">
                  {suggestions.map(([emoji, title, prompt]) => (
                    <button
                      key={title}
                      disabled={loading}
                      onClick={() => sendMessage(prompt)}
                      className="text-left rounded-2xl border border-stone-200 p-4 hover:border-orange-400 hover:bg-orange-50 transition-colors"
                    >
                      <div className="text-2xl mb-2">{emoji}</div>
                      <p className="font-semibold text-sm">{title}</p>
                      <p className="text-xs text-stone-500 mt-1">{prompt}</p>
                    </button>
                  ))}
                </div>

              </div>
            )}

            <div className="space-y-6">
              {messages.map((message, index) => {

                const isUser = message.role === 'user'
                const latest = index === messages.length - 1

                const completedCalls = (message.calls || [])
                  .filter(call => call.success && call.result && !call.result.error)

                const preview = [...completedCalls].reverse()
                  .find(call => call.tool === 'preview_order')

                const order = [...completedCalls].reverse()
                  .find(call =>
                    ['place_order', 'track_order', 'cancel_order'].includes(call.tool)
                  )

                return (
                  <div key={index} className={`flex gap-3 items-start ${
                    isUser ? 'justify-end' : 'justify-start'
                  }`}>

                    {!isUser && (
                      <div className="shrink-0 rounded-xl bg-orange-100 p-2 text-orange-600">
                        <Sparkles size={18} />
                      </div>
                    )}

                    <div className={`min-w-0 max-w-[90%] rounded-2xl p-4 text-sm leading-relaxed break-words ${
                      isUser
                        ? 'bg-stone-900 text-white'
                        : 'bg-[#f8f6f1] text-stone-800'
                    }`}>

                      {isUser ? message.content : (
                        <>
                          <div className="[&_p]:mb-2 [&_p]:whitespace-pre-line [&_ul]:list-disc [&_ol]:list-decimal [&_ul]:pl-5 [&_ol]:pl-5 [&_li]:mb-1">
                            <ReactMarkdown>{message.content}</ReactMarkdown>
                          </div>

                          {!preview && !order && (
                            <DishChoices
                              calls={completedCalls}
                              reply={message.content}
                              loading={loading}
                              sendMessage={sendMessage}
                            />
                          )}

                          {preview && !order && (
                            <OrderPreview
                              data={preview.result}
                              active={latest}
                              loading={loading}
                              sendMessage={sendMessage}
                            />
                          )}

                          {order && (
                            <OrderStatus
                              data={order.result}
                              active={latest}
                              loading={loading}
                              sendMessage={sendMessage}
                            />
                          )}
                        </>
                      )}

                    </div>
                  </div>
                )
              })}
            </div>

            {loading && (
              <div className="mt-5 flex items-center gap-3 rounded-2xl bg-orange-50 p-4 text-sm text-orange-700">
                <LoaderCircle size={20} className="animate-spin shrink-0" />
                Searching menus and checking your preferences...
              </div>
            )}

            <div ref={bottomRef} />

          </div>

          {/* CHAT INPUT */}

          <div className="shrink-0 bg-white p-3 md:p-4 border-t border-stone-100">

            {messages.length > 0 && (
              <div className="flex gap-2 overflow-x-auto pb-3">

                <button
                  disabled={loading}
                  onClick={() => sendMessage('Find more dishes matching my preferences')}
                  className="shrink-0 rounded-full border border-orange-200 px-3 py-2 text-xs text-orange-700 disabled:opacity-50"
                >
                  Find more dishes
                </button>

                <button
                  disabled={loading}
                  onClick={() => sendMessage('Show me my cart')}
                  className="shrink-0 rounded-full border border-stone-200 px-3 py-2 text-xs disabled:opacity-50"
                >
                  View cart
                </button>

                {!!cart?.items?.length && (
                  <button
                    disabled={loading}
                    onClick={() => sendMessage('Preview my order')}
                    className="shrink-0 rounded-full bg-orange-100 px-3 py-2 text-xs font-semibold text-orange-700 disabled:opacity-50"
                  >
                    Review order
                  </button>
                )}

              </div>
            )}

            <VoiceControls
              disabled={loading}
              onTranscript={text => setInput(text.slice(0, 2000))}
              lastReply={
                messages
                  .filter(message => message.role === 'assistant')
                  .at(-1)?.content || ''
              }
            />

            <form
              onSubmit={event => {
                event.preventDefault()
                sendMessage(input)
              }}
              className="flex items-center gap-2 rounded-2xl border border-stone-200 bg-stone-50 p-2 focus-within:border-orange-400"
            >
              <input
                value={input}
                onChange={event => setInput(event.target.value)}
                placeholder="What are you craving today?"
                maxLength={2000}
                disabled={loading}
                aria-label="Message Genie"
                className="flex-1 min-w-0 bg-transparent outline-none px-3 py-3 text-base sm:text-sm"
              />

              <button
                type="submit"
                aria-label="Send message"
                disabled={loading || !input.trim()}
                className="rounded-xl bg-orange-600 p-3 text-white hover:bg-orange-700 disabled:opacity-40"
              >
                <Send size={20} />
              </button>
            </form>

            <p className="text-center text-xs text-stone-400 mt-3">
              Orders are simulated. No real payments or deliveries.
            </p>

          </div>

        </main>

        {/* CART AND MCP ACTIVITY */}

        <aside className={`${
          activePanel === 'cart' ? 'block' : 'hidden'
        } ${
          activePanel !== 'profile' ? 'md:block' : 'md:hidden'
        } xl:block order-3 space-y-4 min-w-0 min-h-0 overflow-y-auto`}>

          <section className="rounded-3xl border border-stone-200 bg-white p-5">

            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <ShoppingBag size={22} className="text-orange-600" />
                <h2 className="font-bold text-lg">Your cart</h2>
              </div>

              <span className="rounded-full bg-orange-100 px-3 py-1 text-xs font-bold text-orange-700">
                {cartError ? '—' : cart?.total_items ?? 0}
              </span>
            </div>

            {cartError ? (
              <div className="text-sm text-red-600">
                Unable to refresh cart.
                <button
                  disabled={loading}
                  onClick={refreshCart}
                  className="block mt-2 underline"
                >
                  Try again
                </button>
              </div>
            ) : !cart ? (
              <p className="text-sm text-stone-500">Loading cart...</p>
            ) : !cart.items?.length ? (
              <div className="rounded-2xl border border-dashed border-stone-200 py-8 text-center text-stone-400">
                <ShoppingBag size={36} className="mx-auto mb-3" />
                <p className="font-semibold text-sm">Your cart is empty</p>
                <p className="mt-1 text-xs">Find something delicious.</p>
              </div>
            ) : (
              <div className="space-y-3">

                {cart.items.map(item => (
                  <div key={item.dish_id} className="flex items-center gap-3 bg-stone-50 rounded-xl p-3">
                    <div className="rounded-xl bg-orange-100 p-3 text-xl">
                      🍽️
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-semibold">{item.name}</p>
                      <p className="text-xs text-stone-500">
                        Qty: {item.quantity}
                      </p>
                    </div>
                    <p className="text-sm font-bold">
                      {money(item.total_price)}
                    </p>
                  </div>
                ))}

                <hr className="border-stone-100 my-3" />

                <PriceRow label="Subtotal" value={cart.subtotal} />
                <PriceRow label="Delivery fee" value={cart.delivery_fee} />
                <PriceRow label="Total" value={cart.total} bold />

                <div className="bg-green-50 rounded-xl p-3 text-xs font-medium text-green-800">
                  Remaining budget: {money(cart.remaining_budget)}
                </div>

                <button
                  disabled={loading}
                  onClick={() => sendMessage('Preview my order')}
                  className="w-full rounded-xl bg-orange-600 p-3 text-sm text-white font-bold hover:bg-orange-700 disabled:opacity-50"
                >
                  Review order →
                </button>

              </div>
            )}

          </section>

          <section className="rounded-3xl bg-white border border-stone-200 p-5">

            <div className="flex items-center gap-2">
              <Activity size={21} className="text-orange-600" />
              <h2 className="font-bold text-lg">MCP activity</h2>
            </div>

            <p className="text-xs text-stone-500 mt-1 mb-4">
              Tools executed by the AI agent
            </p>

            {!toolCalls.length && (
              <p className="text-sm text-stone-400 py-3">
                Tool calls will appear here.
              </p>
            )}

            <div className="space-y-2 max-h-60 overflow-y-auto">

              {[...toolCalls].reverse().map((call, index) => (
                <details
                  key={index}
                  className="rounded-xl border border-stone-100 bg-stone-50 p-3"
                >
                  <summary className="flex items-center gap-2 cursor-pointer">
                    {call.success
                      ? <CheckCircle size={15} className="text-green-600 shrink-0" />
                      : <XCircle size={15} className="text-red-600 shrink-0" />
                    }

                    <span className="text-xs font-mono break-all">
                      {call.tool}
                    </span>
                  </summary>

                  <pre className="mt-3 text-[11px] whitespace-pre-wrap break-all text-stone-500">
                    {JSON.stringify(call.arguments || {}, null, 2)}
                  </pre>
                </details>
              ))}

            </div>

            {metrics && (
              <div className="mt-5">
                <h3 className="font-semibold text-sm mb-3">
                  Latest response metrics
                </h3>

                <div className="grid grid-cols-2 gap-2">

                  {[
                    ['Tool calls', metrics.tool_call_count],
                    ['Latency', metrics.latency_ms == null
                      ? '—'
                      : `${(metrics.latency_ms / 1000).toFixed(2)}s`],
                    ['Input tokens', metrics.input_tokens],
                    ['Output tokens', metrics.output_tokens]
                  ].map(([label, value]) => (
                    <div key={label} className="rounded-xl bg-stone-100 p-3">
                      <p className="text-[11px] text-stone-500">{label}</p>
                      <p className="font-bold text-xl mt-1">
                        {value ?? '—'}
                      </p>
                    </div>
                  ))}

                </div>
              </div>
            )}

          </section>

        </aside>

      </div>
    </div>
  )
}

export default ChatDashboard
