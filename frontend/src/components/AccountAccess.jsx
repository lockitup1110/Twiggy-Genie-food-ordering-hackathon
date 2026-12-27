import ProfileEditor from './ProfileEditor'
import { useState } from 'react'
import {
  Utensils,
  ArrowLeft,
  ArrowRight,
  User,
  ShieldCheck,
  LoaderCircle
} from 'lucide-react'

const cities = [
  'Bengaluru', 'Mumbai', 'Delhi',
  'Hyderabad', 'Chennai', 'Pune'
]

const diets = [
  { value: 'veg', label: 'Vegetarian' },
  { value: 'nonveg', label: 'Non-vegetarian' },
  { value: 'eggetarian', label: 'Eggetarian' },
  { value: 'jain', label: 'Jain' }
]

const allergenOptions = [
  'peanut', 'dairy', 'gluten', 'egg',
  'soy', 'shellfish', 'tree_nut'
]

export default function AccountAccess({
  onBack,
  onGuest,
  onComplete
}) {

  const [mode, setMode] = useState('login')
  const [name, setName] = useState('')
  const [pendingAccount, setPendingAccount] = useState(null)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [address, setAddress] = useState('')
  const [city, setCity] = useState('Bengaluru')
  const [diet, setDiet] = useState('veg')
  const [allergens, setAllergens] = useState([])
  const [budget, setBudget] = useState(500)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const registering = mode === 'register'

  const inputClass =
    'w-full rounded-xl border border-stone-200 ' +
    'bg-stone-50 px-4 py-3 focus:outline-none ' +
    'focus:ring-2 focus:ring-orange-500'

  function toggleAllergen(value) {
    setAllergens(previous =>
      previous.includes(value)
        ? previous.filter(item => item !== value)
        : [...previous, value]
    )
  }

  function changeMode(value) {
    setMode(value)
    setError('')
    setPassword('')
  }

  async function handleSubmit(event) {

    event.preventDefault()

    if (loading) return

    setError('')
    setLoading(true)

    const payload = registering
      ? {
          name: name.trim(),
          email,
          password,
          address,
          city,
          diet,
          allergens,
          budget: Number(budget)
        }
      : {
          email,
          password
        }

    try {

      const response = await fetch(
        `/api/auth/${mode}`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify(payload)
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : 'Please check your account details.'
        )
      }

      if (!data.token || !data.profile) {
        throw new Error('Invalid authentication response.')
      }

      setPassword('')
      if (registering) {
        onComplete(data.profile, data.token)
      } else {
        setPendingAccount(data)
      }

    } catch (err) {

      setError(err.message)

    } finally {

      setLoading(false)

    }
  }


  if (pendingAccount) {
    return (
      <div className="min-h-screen bg-[#f8f6f1] flex items-center justify-center p-5">
        <main className="w-full max-w-md rounded-3xl bg-white p-6 border border-stone-200">
          <h1 className="text-2xl font-bold mb-2">
            Welcome back!
          </h1>
          <p className="text-stone-500 mb-5">
            Review your saved profile and budget before ordering.
          </p>
          <ProfileEditor
            profile={pendingAccount.profile}
            token={pendingAccount.token}
            review
            onSaved={updated => onComplete(updated, pendingAccount.token)}
            onContinue={saved => onComplete(saved, pendingAccount.token)}
          />
        </main>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-[#f8f6f1] p-4 md:p-10">

      <div className="max-w-5xl mx-auto">

        <button
          type="button"
          onClick={onBack}
          disabled={loading}
          className="flex items-center gap-2 mb-6 text-stone-600 font-medium"
        >
          <ArrowLeft size={18} />
          Back to home
        </button>

        <div className="grid lg:grid-cols-[0.85fr_1.15fr] rounded-3xl overflow-hidden border border-stone-200 bg-white">

          <aside className="bg-stone-900 text-white p-8 md:p-10 flex flex-col justify-between">

            <div>

              <div className="flex items-center gap-3">
                <div className="bg-orange-600 rounded-xl p-3">
                  <Utensils size={24} />
                </div>

                <span className="text-xl font-bold">
                  Twiggy<span className="text-orange-400">Genie</span>
                </span>
              </div>

              <h1 className="text-4xl font-bold leading-tight mt-10">
                Good food.
                <span className="block text-orange-400">
                  Your way.
                </span>
              </h1>

              <p className="text-stone-300 mt-5 leading-relaxed">
                Create your personal food profile and return
                to your saved cart whenever you log in.
              </p>

            </div>

            <div className="flex gap-3 mt-10">
              <ShieldCheck className="text-green-400 shrink-0" />

              <p className="text-stone-300 text-sm">
                Your dietary preferences, allergens and budget
                are enforced by backend validation.
              </p>
            </div>

          </aside>

          <main className="p-6 md:p-10">

            <div className="flex gap-2 bg-stone-100 rounded-xl p-1 mb-7">

              {[
                ['login', 'Log in'],
                ['register', 'Sign up']
              ].map(([value, label]) => (

                <button
                  key={value}
                  type="button"
                  disabled={loading}
                  onClick={() => changeMode(value)}
                  className={`flex-1 py-3 rounded-lg font-semibold ${
                    mode === value
                      ? 'bg-white shadow-sm text-orange-700'
                      : 'text-stone-600'
                  }`}
                >
                  {label}
                </button>

              ))}

            </div>

            <h2 className="text-2xl font-bold mb-2">
              {registering
                ? 'Create your account'
                : 'Welcome back'}
            </h2>

            <p className="text-sm text-stone-500 mb-6">
              {registering
                ? 'Set up your personal food preferences.'
                : 'Log in to access your saved profile and cart.'}
            </p>

            <form
              onSubmit={handleSubmit}
              className="space-y-5"
            >


              {registering && (
                <div>
                  <label htmlFor="account-name" className="block text-sm font-semibold mb-2">
                    Full name
                  </label>
                  <input
                    id="account-name"
                    autoComplete="name"
                    value={name}
                    onChange={e => setName(e.target.value)}
                    maxLength={100}
                    required
                    disabled={loading}
                    className={inputClass}
                    placeholder="Your full name"
                  />
                </div>
              )}

              <div>
                <label htmlFor="account-email" className="block text-sm font-semibold mb-2">
                  Email
                </label>

                <input
                  id="account-email"
                  type="email"
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                  autoComplete="email"
                  maxLength={254}
                  required
                  disabled={loading}
                  className={inputClass}
                  placeholder="you@example.com"
                />
              </div>

              <div>
                <label htmlFor="account-password" className="block text-sm font-semibold mb-2">
                  Password
                </label>

                <input
                  id="account-password"
                  type="password"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  autoComplete={registering ? 'new-password' : 'current-password'}
                  minLength={registering ? 8 : 1}
                  maxLength={128}
                  required
                  disabled={loading}
                  className={inputClass}
                  placeholder={registering ? 'At least 8 characters' : 'Your password'}
                />
              </div>

              {registering && (

                <>

                  <div>
                    <label htmlFor="account-address" className="block text-sm font-semibold mb-2">
                      Delivery address
                    </label>

                    <textarea
                      id="account-address"
                      value={address}
                      onChange={e => setAddress(e.target.value)}
                      minLength={5}
                      maxLength={500}
                      required
                      disabled={loading}
                      rows={2}
                      className={inputClass}
                      placeholder="Enter a demo delivery address"
                    />

                    <p className="text-xs text-stone-500 mt-1">
                      Orders are simulated. You may use a fictional address.
                    </p>
                  </div>

                  <div className="grid sm:grid-cols-2 gap-4">

                    <div>
                      <label htmlFor="account-city" className="block text-sm font-semibold mb-2">
                        City
                      </label>

                      <select
                        id="account-city"
                        value={city}
                        onChange={e => setCity(e.target.value)}
                        disabled={loading}
                        className={inputClass}
                      >
                        {cities.map(item => (
                          <option key={item}>{item}</option>
                        ))}
                      </select>
                    </div>

                    <div>
                      <label htmlFor="account-budget" className="block text-sm font-semibold mb-2">
                        Default budget (₹)
                      </label>

                      <input
                        id="account-budget"
                        type="number"
                        min="1"
                        max="100000"
                        step="0.01"
                        value={budget}
                        onChange={e => setBudget(e.target.value)}
                        required
                        disabled={loading}
                        className={inputClass}
                      />
                    </div>

                  </div>

                  <div>
                    <label htmlFor="account-diet" className="block text-sm font-semibold mb-2">
                      Dietary preference
                    </label>

                    <select
                      id="account-diet"
                      value={diet}
                      onChange={e => setDiet(e.target.value)}
                      disabled={loading}
                      className={inputClass}
                    >
                      {diets.map(item => (
                        <option key={item.value} value={item.value}>
                          {item.label}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>

                    <p className="text-sm font-semibold mb-3">
                      Food allergies
                    </p>

                    <div className="flex flex-wrap gap-2">

                      {allergenOptions.map(value => (

                        <button
                          key={value}
                          type="button"
                          disabled={loading}
                          aria-pressed={allergens.includes(value)}
                          onClick={() => toggleAllergen(value)}
                          className={`rounded-full px-4 py-2 border text-sm capitalize ${
                            allergens.includes(value)
                              ? 'bg-orange-50 border-orange-600 text-orange-700'
                              : 'border-stone-200 text-stone-600'
                          }`}
                        >
                          {value.replaceAll('_', ' ')}
                        </button>

                      ))}

                    </div>

                  </div>

                </>

              )}

              {error && (
                <div role="alert" className="bg-red-50 text-red-700 rounded-xl p-3 text-sm">
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full flex justify-center items-center gap-3 bg-orange-600 hover:bg-orange-700 text-white font-semibold rounded-xl py-4 disabled:opacity-50"
              >
                {loading ? (
                  <LoaderCircle size={20} className="animate-spin" />
                ) : (
                  <>
                    {registering ? 'Create account' : 'Log in'}
                    <ArrowRight size={20} />
                  </>
                )}
              </button>

            </form>

            <div className="border-t border-stone-200 mt-6 pt-6">

              <button
                type="button"
                disabled={loading}
                onClick={onGuest}
                className="w-full flex justify-center items-center gap-2 border border-stone-200 rounded-xl py-3 font-semibold text-stone-700 hover:bg-stone-50"
              >
                <User size={18} />
                Continue as guest
              </button>

              <p className="text-xs text-stone-500 text-center mt-4">
                Simulated ordering. No real payments or deliveries.
              </p>

            </div>

          </main>

        </div>

      </div>

    </div>
  )
}