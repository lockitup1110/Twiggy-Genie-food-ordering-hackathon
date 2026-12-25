
import { useState } from 'react'
import {
  Utensils, ArrowLeft, ArrowRight,
  MapPin, ShieldCheck, Sparkles, LoaderCircle
} from 'lucide-react'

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
        throw new Error('Unable to create your profile.')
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
    <div className="min-h-screen bg-orange-50 px-4 py-10">

      <div className="max-w-xl mx-auto">

        <button
          onClick={onBack}
          disabled={loading}
          className="flex items-center gap-2 text-stone-600 mb-6"
        >
          <ArrowLeft size={18} />
          Back
        </button>

        <div className="bg-white rounded-3xl shadow-xl p-6 md:p-9">

          <div className="flex items-center gap-3 mb-6">

            <div className="bg-orange-500 text-white p-3 rounded-xl">
              <Utensils size={25} />
            </div>

            <h2 className="text-xl font-bold text-orange-600">
              Twiggy Genie
            </h2>

          </div>

          <h1 className="text-3xl font-bold text-stone-800">
            Let's get to know you!
          </h1>

          <p className="text-stone-500 mt-2 mb-8">
            Personalize your food ordering experience.
          </p>

          <form onSubmit={handleSubmit} className="space-y-7">

            {/* City */}

            <div>

              <label className="flex items-center gap-2 font-semibold mb-3">
                <MapPin size={18} className="text-orange-500" />
                Delivery city
              </label>

              <select
                value={city}
                onChange={e => setCity(e.target.value)}
                className="w-full border border-stone-200 rounded-xl p-3 bg-white"
              >
                <option>Bengaluru</option>
                <option>Mumbai</option>
                <option>Delhi</option>
                <option>Hyderabad</option>
                <option>Chennai</option>
                <option>Pune</option>
                <option>Kolkata</option>
              </select>

            </div>

            {/* Dietary preferences */}

            <div>

              <label className="font-semibold block mb-3">
                Dietary preference
              </label>

              <div className="grid grid-cols-2 gap-3">

                {diets.map(item => (

                  <button
                    key={item.value}
                    type="button"
                    aria-pressed={diet === item.value}
                    onClick={() => setDiet(item.value)}
                    className={`p-4 rounded-xl border text-left transition-all ${
                      diet === item.value
                        ? 'border-orange-500 bg-orange-50 text-orange-700'
                        : 'border-stone-200 hover:border-orange-300'
                    }`}
                  >
                    <span className="text-2xl block mb-2">
                      {item.emoji}
                    </span>

                    <span className="text-sm font-medium">
                      {item.label}
                    </span>

                  </button>

                ))}

              </div>

            </div>

            {/* Allergies */}

            <div>

              <label className="flex items-center gap-2 font-semibold mb-2">
                <ShieldCheck size={18} className="text-orange-500" />
                Food allergies
              </label>

              <p className="text-sm text-stone-500 mb-3">
                Select all that apply. Leave empty if none.
              </p>

              <div className="flex flex-wrap gap-2">

                {allergenOptions.map(allergen => (

                  <button
                    key={allergen}
                    type="button"
                    aria-pressed={allergens.includes(allergen)}
                    onClick={() => toggleAllergen(allergen)}
                    className={`px-4 py-2 rounded-full border text-sm capitalize ${
                      allergens.includes(allergen)
                        ? 'bg-orange-100 border-orange-500 text-orange-700'
                        : 'border-stone-200 text-stone-600'
                    }`}
                  >
                    {allergen.replace('_', ' ')}
                  </button>

                ))}

              </div>

            </div>

            {/* Budget */}

            <div>

              <div className="flex justify-between items-center mb-3">

                <label htmlFor="budget" className="font-semibold">
                  Your budget
                </label>

                <span className="text-2xl font-bold text-orange-600">
                  ₹{budget}
                </span>

              </div>

              <input
                id="budget"
                type="number"
                min="1"
                max="100000"
                step="0.01"
                required
                value={budget}
                onChange={e => setBudget(e.target.value)}
                className="w-full border border-stone-200 rounded-xl p-3"
              />

            </div>

            {error && (
              <div className="bg-red-50 text-red-700 p-3 rounded-xl text-sm">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-orange-500 hover:bg-orange-600 text-white rounded-xl py-4 font-semibold flex items-center justify-center gap-3 disabled:opacity-60"
            >

              {loading ? (
                <>
                  <LoaderCircle className="animate-spin" size={20} />
                  Creating your profile...
                </>
              ) : (
                <>
                  <Sparkles size={20} />
                  Meet Your Genie
                  <ArrowRight size={20} />
                </>
              )}

            </button>

            <p className="text-xs text-stone-400 text-center">
              Simulated food ordering. Allergy checks are based
              on available dish information and cannot guarantee
              absence of cross-contamination.
            </p>

          </form>

        </div>

      </div>

    </div>
  )
}

export default Onboarding
