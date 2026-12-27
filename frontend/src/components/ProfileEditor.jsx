import { useState } from 'react'
import { Pencil, User, LoaderCircle } from 'lucide-react'

const cities = [
  'Bengaluru', 'Mumbai', 'Delhi',
  'Hyderabad', 'Chennai', 'Pune'
]

const diets = [
  { value: 'veg', label: '🥗 Vegetarian' },
  { value: 'nonveg', label: '🍗 Non-vegetarian' },
  { value: 'jain', label: '🌿 Jain' },
  { value: 'eggetarian', label: '🥚 Eggetarian' }
]

const allergenOptions = [
  'peanut', 'dairy', 'gluten', 'egg',
  'soy', 'shellfish', 'tree_nut'
]

export default function ProfileEditor({
  profile,
  token,
  onSaved,
  onContinue,
  review = false,
  disabled = false
}) {

  const [editing, setEditing] = useState(review)
  const [name, setName] = useState(profile.name || '')
  const [address, setAddress] = useState(profile.address || '')
  const [city, setCity] = useState(profile.city)
  const [diet, setDiet] = useState(profile.diet)
  const [allergens, setAllergens] = useState(profile.allergens || [])
  const [budget, setBudget] = useState(profile.budget)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const availableAllergens = [
    ...new Set([...allergenOptions, ...(profile.allergens || [])])
  ]

  const removedAllergens = (profile.allergens || [])
    .filter(item => !allergens.includes(item))

  const inputClass =
    'w-full mt-1 rounded-xl border border-stone-200 ' +
    'bg-white p-3 focus:outline-none focus:ring-2 focus:ring-orange-500'

  function toggleAllergen(value) {
    setAllergens(previous =>
      previous.includes(value)
        ? previous.filter(item => item !== value)
        : [...previous, value]
    )
  }

  function resetForm() {
    setName(profile.name || '')
    setAddress(profile.address || '')
    setCity(profile.city)
    setDiet(profile.diet)
    setAllergens(profile.allergens || [])
    setBudget(profile.budget)
    setError('')
    setEditing(false)
  }

  async function saveProfile(event) {

    event.preventDefault()
    setSaving(true)
    setError('')

    try {

      const response = await fetch('/api/auth/profile', {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          name: name.trim(),
          address: address.trim(),
          city,
          diet,
          allergens,
          budget: Number(budget)
        })
      })

      const updated = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof updated.detail === 'string'
            ? updated.detail
            : 'Please check your preferences.'
        )
      }

      setEditing(false)
      onSaved(updated)

    } catch (err) {

      setError(err.message)

    } finally {

      setSaving(false)

    }
  }

  return (

    <div className="rounded-2xl border border-stone-200 bg-stone-50 p-4 mb-5 space-y-4">

      <div className="flex items-center gap-3">

        <div className="bg-orange-100 text-orange-600 p-3 rounded-full shrink-0">
          <User size={22} />
        </div>

        <div className="min-w-0">
          <p className="font-bold break-words">
            {profile.name || 'Your account'}
          </p>

          <p className="text-xs text-stone-500 break-all">
            {profile.email}
          </p>
        </div>

      </div>

      {editing ? (

        <form onSubmit={saveProfile} className="space-y-4">

          <label className="block text-sm font-semibold">
            Full name

            <input
              value={name}
              onChange={e => setName(e.target.value)}
              maxLength={100}
              required
              disabled={saving || disabled}
              className={inputClass}
            />

          </label>

          <label className="block text-sm font-semibold">
            Delivery address

            <textarea
              value={address}
              onChange={e => setAddress(e.target.value)}
              minLength={5}
              maxLength={500}
              rows={2}
              required
              disabled={saving || disabled}
              className={inputClass}
            />

          </label>

          <label className="block text-sm font-semibold">
            Delivery city

            <select
              value={city}
              onChange={e => setCity(e.target.value)}
              disabled={saving || disabled}
              className={inputClass}
            >
              {cities.map(item => (
                <option key={item}>{item}</option>
              ))}
            </select>

          </label>

          <div>

            <p className="text-sm font-semibold mb-2">
              Dietary preference
            </p>

            <div className="grid grid-cols-2 gap-2">

              {diets.map(item => (

                <button
                  key={item.value}
                  type="button"
                  disabled={saving || disabled}
                  onClick={() => setDiet(item.value)}
                  aria-pressed={diet === item.value}
                  className={`rounded-xl border p-3 text-xs font-semibold text-left ${
                    diet === item.value
                      ? 'border-orange-500 bg-orange-50 text-orange-700'
                      : 'border-stone-200 bg-white text-stone-700'
                  }`}
                >
                  {item.label}
                </button>

              ))}

            </div>

          </div>

          <div>

            <p className="text-sm font-semibold mb-2">
              Allergen restrictions
            </p>

            <div className="flex flex-wrap gap-2">

              {availableAllergens.map(item => (

                <button
                  key={item}
                  type="button"
                  disabled={saving || disabled}
                  onClick={() => toggleAllergen(item)}
                  aria-pressed={allergens.includes(item)}
                  className={`rounded-full border px-3 py-2 text-xs capitalize ${
                    allergens.includes(item)
                      ? 'bg-orange-100 border-orange-500 text-orange-800'
                      : 'bg-white border-stone-200 text-stone-600'
                  }`}
                >
                  {item.replace(/_/g, ' ')}
                </button>

              ))}

            </div>

            <p className="text-xs text-stone-500 mt-2">
              If ordering for friends, include everyone's
              allergy restrictions. They apply to the entire order.
            </p>

            {removedAllergens.length > 0 && (

              <label className="flex gap-2 items-start mt-3 p-3 rounded-xl bg-amber-50 text-xs text-amber-900">

                <input type="checkbox" required />

                I confirm that the removed allergen
                restrictions are not needed for this order.

              </label>

            )}

          </div>

          <label className="block text-sm font-semibold">
            Order budget (₹)

            <input
              type="number"
              min="1"
              max="100000"
              step="0.01"
              value={budget}
              onChange={e => setBudget(e.target.value)}
              disabled={saving || disabled}
              required
              className={inputClass}
            />

          </label>

          {error && (
            <p role="alert" className="text-sm text-red-600">
              {error}
            </p>
          )}

          <p className="text-xs text-stone-500">
            These preferences are saved to your account
            and can be reviewed whenever you log in.
          </p>

          <button
            type="submit"
            disabled={saving || disabled}
            className="w-full flex items-center justify-center gap-2 rounded-xl bg-orange-600 text-white font-semibold py-3 disabled:opacity-50"
          >

            {saving && (
              <LoaderCircle size={18} className="animate-spin" />
            )}

            {review ? 'Save and start ordering' : 'Save preferences'}

          </button>

          {onContinue ? (

            <button
              type="button"
              disabled={saving}
              onClick={() => onContinue(profile)}
              className="w-full py-2 text-sm font-semibold text-stone-600"
            >
              Continue with saved preferences
            </button>

          ) : (

            <button
              type="button"
              disabled={saving}
              onClick={resetForm}
              className="w-full py-2 text-sm text-stone-600"
            >
              Cancel
            </button>

          )}

        </form>

      ) : (

        <>

          <div>
            <p className="text-xs text-stone-500">
              Delivery address
            </p>
            <p className="text-sm break-words">
              {profile.address || 'Not provided'}
            </p>
          </div>

          <button
            type="button"
            disabled={disabled}
            onClick={() => setEditing(true)}
            className="w-full flex justify-center items-center gap-2 rounded-xl border border-orange-200 text-orange-700 py-2 text-sm font-semibold disabled:opacity-50"
          >
            <Pencil size={15} />
            Edit profile
          </button>

        </>

      )}

    </div>

  )
}