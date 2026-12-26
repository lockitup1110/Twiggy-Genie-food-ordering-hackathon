
import { useState } from 'react'
import {
  Utensils, ArrowLeft, ArrowRight,
  MapPin, ShieldCheck, Sparkles, LoaderCircle
} from 'lucide-react'

const cities = [
  'Bengaluru', 'Mumbai', 'Delhi',
  'Hyderabad', 'Chennai', 'Pune'
]

const diets = [
  { value: 'veg', label: 'Vegetarian', emoji: '🥗' },
  { value: 'nonveg', label: 'Non-vegetarian', emoji: '🍗' },
  { value: 'eggetarian', label: 'Eggetarian', emoji: '🥚' },
  { value: 'jain', label: 'Jain', emoji: '🌱' }
]

const allergenOptions = [
  'peanut', 'dairy', 'gluten', 'egg',
  'soy', 'shellfish', 'tree_nut'
]

function Onboarding({ onBack, onComplete }) {

  const [city, setCity] = useState('Bengaluru')
  const [diet, setDiet] = useState('veg')
  const [allergens, setAllergens] = useState([])
  const [budget, setBudget] = useState(500)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  function toggleAllergen(allergen) {
    setAllergens(previous =>
      previous.includes(allergen)
        ? previous.filter(item => item !== allergen)
        : [...previous, allergen]
    )
  }

  async function handleSubmit(event) {

    event.preventDefault()

    if (loading) return

    setError('')
    setLoading(true)

    const profile = {
      city,
      diet,
      allergens,
      budget: Number(budget)
    }

    try {
      const response = await fetch('/api/eval/token', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(profile)
      })

      if (!response.ok) {
        throw new Error('Unable to create your profile. Please try again.')
      }

      const data = await response.json()

      if (!data.token) {
        throw new Error('Authentication token missing.')
      }

      onComplete(profile, data.token)

    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#f8f6f1] px-4 py-6 md:py-10">

      <div className="mx-auto max-w-6xl">

        <button
          onClick={onBack}
          disabled={loading}
          className="mb-6 flex items-center gap-2 text-sm font-medium text-stone-600 hover:text-orange-600"
        >
          <ArrowLeft size={18} />
          Back to home
        </button>

        <div className="grid lg:grid-cols-[0.8fr_1.2fr] rounded-3xl bg-white border border-stone-200 overflow-hidden">

          <aside className="bg-stone-900 text-white p-6 md:p-10 flex flex-col justify-between">

            <div>
              <div className="inline-flex items-center gap-3">
                <div className="rounded-xl bg-orange-600 p-3">
                  <Utensils size={24} />
                </div>
                <span className="text-xl font-bold">
                  Twiggy<span className="text-orange-400">Genie</span>
                </span>
              </div>

              <h1 className="text-3xl md:text-4xl font-bold mt-8 leading-tight">
                Let's make it
                <span className="text-orange-400"> yours.</span>
              </h1>

              <p className="text-stone-300 text-sm md:text-base mt-4 leading-relaxed">
                Set your preferences so Genie can recommend meals
                that fit your dietary needs, city and budget.
              </p>
            </div>

            <div className="hidden lg:block space-y-5 mt-12">

              <div className="flex gap-3">
                <ShieldCheck className="text-green-400 shrink-0" />
                <div>
                  <p className="font-semibold">Preference protection</p>
                  <p className="text-sm text-stone-400 mt-1">
                    Backend checks enforce your selected restrictions.
                  </p>
                </div>
              </div>

              <div className="flex gap-3">
                <Sparkles className="text-orange-400 shrink-0" />
                <div>
                  <p className="font-semibold">Conversational ordering</p>
                  <p className="text-sm text-stone-400 mt-1">
                    Tell Genie what you are craving in your own words.
                  </p>
                </div>
              </div>

            </div>

          </aside>

          <main className="p-5 md:p-9">

            <h2 className="text-2xl font-bold tracking-tight">
              Your food profile
            </h2>

            <p className="text-sm text-stone-500 mt-2 mb-7">
              Continue as a guest. No registration required.
            </p>

            <form onSubmit={handleSubmit} className="space-y-6">

              <div>

                <label htmlFor="city" className="flex items-center gap-2 font-semibold mb-3">
                  <MapPin size={18} className="text-orange-600" />
                  Delivery city
                </label>

                <select
                  id="city"
                  value={city}
                  disabled={loading}
                  onChange={e => setCity(e.target.value)}
                  className="w-full rounded-xl border border-stone-200 bg-stone-50 p-3"
                >
                  {cities.map(item => (
                    <option key={item}>{item}</option>
                  ))}
                </select>

              </div>

              <div>

                <p className="font-semibold mb-3">
                  Dietary preference
                </p>

                <div className="grid grid-cols-2 gap-3">

                  {diets.map(item => (
                    <button
                      key={item.value}
                      type="button"
                      disabled={loading}
                      aria-pressed={diet === item.value}
                      onClick={() => setDiet(item.value)}
                      className={`rounded-xl border p-3 text-left transition-colors ${
                        diet === item.value
                          ? 'bg-orange-50 border-orange-600 text-orange-700'
                          : 'border-stone-200 hover:border-orange-300'
                      }`}
                    >
                      <span className="block text-2xl mb-2">
                        {item.emoji}
                      </span>

                      <span className="text-sm font-semibold">
                        {item.label}
                      </span>
                    </button>
                  ))}

                </div>
              </div>

              <div>

                <p className="flex items-center gap-2 font-semibold mb-2">
                  <ShieldCheck size={18} className="text-green-600" />
                  Food allergies
                </p>

                <p className="text-xs text-stone-500 mb-3">
                  Select all that apply, or leave empty if none.
                </p>

                <div className="flex flex-wrap gap-2">

                  {allergenOptions.map(allergen => (
                    <button
                      key={allergen}
                      type="button"
                      disabled={loading}
                      aria-pressed={allergens.includes(allergen)}
                      onClick={() => toggleAllergen(allergen)}
                      className={`rounded-full border px-4 py-2 text-sm capitalize ${
                        allergens.includes(allergen)
                          ? 'border-orange-600 bg-orange-100 text-orange-700'
                          : 'border-stone-200 text-stone-600'
                      }`}
                    >
                      {allergen.replaceAll('_', ' ')}
                    </button>
                  ))}

                </div>
              </div>

              <div>

                <label htmlFor="budget" className="block font-semibold mb-3">
                  Maximum order budget (₹)
                </label>

                <input
                  id="budget"
                  type="number"
                  min="1"
                  max="100000"
                  step="0.01"
                  required
                  disabled={loading}
                  value={budget}
                  onChange={e => setBudget(e.target.value)}
                  className="w-full rounded-xl border border-stone-200 bg-stone-50 p-3"
                />

                <div className="flex flex-wrap gap-2 mt-3">

                  {[200, 300, 500, 1000].map(amount => (
                    <button
                      key={amount}
                      type="button"
                      disabled={loading}
                      onClick={() => setBudget(amount)}
                      className={`rounded-full border px-3 py-2 text-xs font-medium ${
                        Number(budget) === amount
                          ? 'bg-orange-100 text-orange-700 border-orange-500'
                          : 'text-stone-600 border-stone-200'
                      }`}
                    >
                      ₹{amount}
                    </button>
                  ))}

                </div>

                <p className="text-xs text-stone-500 mt-2">
                  Includes simulated delivery charges.
                </p>

              </div>

              {error && (
                <div role="alert" className="rounded-xl bg-red-50 text-red-700 p-3 text-sm">
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="flex items-center justify-center gap-3 w-full rounded-xl bg-orange-600 text-white font-bold py-4 hover:bg-orange-700 disabled:opacity-50"
              >
                {loading ? (
                  <>
                    <LoaderCircle size={20} className="animate-spin" />
                    Creating your profile...
                  </>
                ) : (
                  <>
                    Start chatting with Genie
                    <ArrowRight size={19} />
                  </>
                )}
              </button>

              <p className="text-xs text-stone-400 text-center leading-relaxed">
                Simulated ordering. Allergen checks use dataset metadata and cannot guarantee absence of cross-contamination.
              </p>

            </form>

          </main>

        </div>

      </div>

    </div>
  )
}

export default Onboarding
