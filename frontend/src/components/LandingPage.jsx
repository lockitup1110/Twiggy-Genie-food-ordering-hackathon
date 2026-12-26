
import {
  Utensils, Sparkles, ArrowRight,
  ShieldCheck, MessageCircle, ShoppingBag
} from 'lucide-react'

function LandingPage({ onStart }) {

  const steps = [
    {
      icon: ShieldCheck,
      title: 'Set your preferences',
      text: 'Choose your city, diet, allergies and budget.'
    },
    {
      icon: MessageCircle,
      title: 'Just ask Genie',
      text: 'Describe what you are craving in your own words.'
    },
    {
      icon: ShoppingBag,
      title: 'Review and order',
      text: 'Check your cart, delivery estimate and total before confirming.'
    }
  ]

  return (
    <div className="min-h-screen bg-[#f8f6f1] text-stone-900">

      <header className="border-b border-stone-200">

        <div className="mx-auto max-w-7xl px-5 md:px-10 py-4 flex items-center justify-between gap-3">

          <div className="flex items-center gap-3">

            <div className="rounded-2xl bg-orange-600 text-white p-3">
              <Utensils size={23} />
            </div>

            <span className="text-xl md:text-2xl font-bold tracking-tight">
              Twiggy<span className="text-orange-600">Genie</span>
            </span>

          </div>

          <a
            href="#how-it-works"
            className="hidden md:block text-sm text-stone-600 hover:text-orange-600"
          >
            How it works
          </a>

          <button
            onClick={onStart}
            className="rounded-xl bg-stone-900 px-4 py-3 text-white font-semibold text-xs sm:text-sm hover:bg-stone-700"
          >
            Get started
          </button>

        </div>

      </header>

      <main className="max-w-7xl mx-auto px-5 md:px-10 py-8 md:py-14">

        <section className="grid lg:grid-cols-[1.1fr_0.9fr] items-center gap-8 lg:gap-14">

          <div className="py-3 md:py-8">

            <div className="inline-flex items-center gap-2 rounded-full bg-orange-100 text-orange-700 px-4 py-2 text-xs font-semibold">
              <Sparkles size={16} />
              Powered by Gemini + MCP
            </div>

            <h1 className="text-5xl sm:text-6xl xl:text-7xl tracking-tight font-bold leading-[1.05] mt-6">
              Craving
              <br />
              something?
              <br />
              <span className="text-orange-600">
                Just ask Genie.
              </span>
            </h1>

            <p className="mt-6 max-w-lg text-base md:text-lg text-stone-500 leading-relaxed">
              Discover and order food through a simple conversation.
              Your preferences, dietary restrictions and budget come first.
            </p>

            <button
              onClick={onStart}
              className="mt-7 inline-flex items-center gap-4 rounded-2xl bg-orange-600 text-white px-6 py-4 font-bold hover:bg-orange-700 transition-colors"
            >
              Start a conversation
              <ArrowRight size={21} />
            </button>

            <p className="mt-3 text-xs text-stone-500">
              Continue as a guest. No payment required.
            </p>

            <div className="mt-8 max-w-lg rounded-2xl border border-stone-200 bg-white p-4">

              <div className="flex items-center gap-2 mb-3">
                <MessageCircle size={16} className="text-orange-600" />
                <p className="text-xs font-semibold text-stone-500">
                  Try asking
                </p>
              </div>

              <p className="text-sm font-medium leading-relaxed">
                "Find me something spicy under ₹300,
                without peanuts, that arrives in 30 minutes."
              </p>

            </div>

          </div>

          <div className="relative">

            <div className="overflow-hidden rounded-[28px] bg-orange-100 aspect-[4/3] lg:aspect-[4/5] lg:max-h-[650px]">

              <img
                src="/food-hero.png"
                alt="Indian masala dosa and biryani served with accompaniments"
                className="w-full h-full object-cover"
              />

            </div>

            <span className="absolute bottom-3 right-3 text-[10px] text-white bg-black/50 rounded-full px-3 py-1">
              Illustrative food image
            </span>

          </div>

        </section>

        <section className="mt-8 md:mt-12 grid grid-cols-3 gap-2 md:gap-5 border-y border-stone-200 py-6">

          {[
            ['120', 'Restaurants'],
            ['3,000', 'Dishes'],
            ['6', 'Supported cities']
          ].map(([value, label]) => (
            <div key={label} className="text-center">
              <p className="text-2xl md:text-4xl font-bold tracking-tight">
                {value}
              </p>
              <p className="text-xs md:text-sm text-stone-500 mt-1">
                {label}
              </p>
            </div>
          ))}

        </section>

        <section id="how-it-works" className="py-10 md:py-14">

          <h2 className="text-3xl font-bold tracking-tight mb-6">
            How it works
          </h2>

          <div className="grid md:grid-cols-3 gap-4">

            {steps.map(({ icon: Icon, title, text }) => (
              <div
                key={title}
                className="rounded-2xl border border-stone-200 bg-white p-6"
              >
                <div className="inline-flex rounded-xl bg-orange-100 text-orange-600 p-3">
                  <Icon size={24} />
                </div>

                <h3 className="mt-4 font-bold text-lg">
                  {title}
                </h3>

                <p className="text-sm text-stone-500 mt-2 leading-relaxed">
                  {text}
                </p>
              </div>
            ))}

          </div>

        </section>

        <section className="rounded-3xl bg-stone-900 p-6 md:p-10 text-white flex flex-wrap items-center justify-between gap-5">

          <div>
            <h2 className="text-2xl md:text-3xl font-bold">
              Ready to find your next meal?
            </h2>
            <p className="text-sm text-stone-400 mt-2">
              Start with a conversation.
            </p>
          </div>

          <button
            onClick={onStart}
            className="flex items-center gap-3 bg-orange-600 hover:bg-orange-700 text-white rounded-xl px-5 py-4 font-semibold"
          >
            Meet your Genie
            <ArrowRight size={20} />
          </button>

        </section>

      </main>

      <footer className="border-t border-stone-200 text-center px-5 py-5">
        <p className="text-xs text-stone-500">
          Twiggy Genie · AI-powered food ordering prototype ·
          Simulated orders and deliveries only
        </p>
      </footer>

    </div>
  )
}

export default LandingPage
