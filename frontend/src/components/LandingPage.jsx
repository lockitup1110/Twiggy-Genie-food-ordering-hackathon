import { Utensils, Sparkles, ArrowRight } from 'lucide-react'

function LandingPage({ onStart }) {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-orange-50 px-6">

      <div className="bg-orange-500 text-white p-5 rounded-3xl shadow-lg">
        <Utensils size={40} />
      </div>

      <div className="mt-6 flex items-center gap-2 bg-orange-100 text-orange-700 px-4 py-2 rounded-full">
        <Sparkles size={16} />
        <span className="text-sm font-medium">
          Powered by Gemini + MCP
        </span>
      </div>

      <h1 className="mt-6 text-5xl md:text-6xl font-bold text-orange-600 text-center">
        Twiggy Genie
      </h1>

      <p className="mt-4 text-xl text-stone-600 text-center">
        Your cravings. Your preferences. Your AI genie.
      </p>

      <p className="mt-3 text-stone-500 text-center">
        Discover, order and track your favourite food through conversation.
      </p>

      <button
        onClick={onStart}
        className="mt-8 flex items-center gap-3 rounded-xl bg-orange-500 px-7 py-4 text-white font-semibold hover:bg-orange-600 transition-all shadow-lg"
      >
        Let's Order Food
        <ArrowRight size={20} />
      </button>

    </div>
  )
}

export default LandingPage