
import { useState, useRef, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import {
  Utensils, Sparkles, Send, MapPin,
  Leaf, ShieldCheck, ShoppingBag,
  Activity, LoaderCircle, User,
  LogOut, CheckCircle, XCircle
} from 'lucide-react'

const dietLabels = {
  veg: 'Vegetarian',
  nonveg: 'Non-vegetarian',
  eggetarian: 'Eggetarian',
  jain: 'Jain'
}

const suggestions = [
  'Find South Indian food within my budget',
  'Recommend dishes matching my preferences',
  'Show me my cart'
]

function ChatDashboard({ profile, token, onLogout }) {

  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [toolCalls, setToolCalls] = useState([])
  const [metrics, setMetrics] = useState(null)
  const [cart, setCart] = useState(null)
  const [cartError, setCartError] = useState(false)

  const bottomRef = useRef(null)
  const busyRef = useRef(false)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: 'smooth'
    })
  }, [messages, loading])

  useEffect(() => {

    let active = true

    fetch('/api/cart', {
      headers: {
        Authorization: `Bearer ${token}`
      }
    })
      .then(response => {
        if (!response.ok) throw new Error('Cart unavailable')
        return response.json()
      })
      .then(data => {
        if (active) setCart(data)
      })
      .catch(() => {
        if (active) setCartError(true)
      })

    return () => {
      active = false
    }

  }, [token])

  async function refreshCart() {

    try {

      const response = await fetch('/api/cart', {
        headers: {
          Authorization: `Bearer ${token}`
        }
      })

      if (!response.ok) {
        throw new Error('Cart unavailable')
      }

      const data = await response.json()

      setCart(data)
      setCartError(false)

    } catch {
      setCartError(true)
    }
  }

  async function sendMessage(text) {

    const message = text.trim()

    if (!message || busyRef.current) return

    busyRef.current = true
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

        body: JSON.stringify({
          message
        })
      })

      if (!response.ok) {
        throw new Error(
          'The assistant is temporarily unavailable. Check your cart or order status before retrying.'
        )
      }

      const data = await response.json()

      setMessages(previous => [
        ...previous,
        {
          role: 'assistant',
          content: data.reply
        }
      ])

      setToolCalls(previous => [
        ...previous,
        ...(data.tool_calls || [])
      ].slice(-30))

      setMetrics(data.metrics || null)

    } catch (error) {

      setMessages(previous => [
        ...previous,
        {
          role: 'assistant',
          content: error.message
        }
      ])

    } finally {

      await refreshCart()
      setLoading(false)
      busyRef.current = false

    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    sendMessage(input)
  }

  const remaining = cart?.remaining_budget ?? profile.budget

  const budgetUsed = Math.min(
    100,
    Math.max(
      0,
      ((profile.budget - remaining) / profile.budget) * 100
    )
  )

  return (

    <div className="min-h-screen bg-orange-50">

      {/* HEADER */}

      <header className="bg-white border-b border-orange-100 px-5 py-4 flex items-center justify-between">

        <div className="flex items-center gap-3">

          <div className="bg-orange-500 text-white rounded-xl p-3">
            <Utensils size={24} />
          </div>

          <div>
            <h1 className="font-bold text-xl text-orange-600">
              Twiggy Genie
            </h1>

            <p className="text-xs text-stone-500">
              Powered by Gemini + MCP
            </p>
          </div>

        </div>

        <button
          onClick={onLogout}
          disabled={loading}
          className="flex items-center gap-2 text-stone-500 text-sm disabled:opacity-50"
        >
          <LogOut size={17} />
          Exit session
        </button>

      </header>

      <div className="grid grid-cols-1 lg:grid-cols-[230px_minmax(0,1fr)_280px]">

        {/* LEFT SIDEBAR */}

        <aside className="bg-orange-50 border-r border-orange-100 p-5">

          <h2 className="text-xs font-bold text-stone-500 mb-5">
            YOUR PROFILE
          </h2>

          <div className="space-y-4 text-sm">

            <div className="flex items-center gap-3">
              <MapPin size={18} className="text-orange-500" />
              {profile.city}
            </div>

            <div className="flex items-center gap-3">
              <Leaf size={18} className="text-green-600" />
              {dietLabels[profile.diet]}
            </div>

            <div className="flex items-start gap-3">
              <ShieldCheck size={18} className="text-orange-500 shrink-0" />

              <span>
                {profile.allergens.length
                  ? profile.allergens.join(', ').replaceAll('_', ' ')
                  : 'No listed allergies'}
              </span>
            </div>

          </div>

          <hr className="my-6 border-orange-200" />

          <p className="text-xs text-stone-500 font-semibold">
            YOUR BUDGET
          </p>

          <p className="text-3xl font-bold text-orange-600 mt-2">
            ₹{profile.budget}
          </p>

          <div className="w-full bg-orange-200 h-2 rounded-full mt-4 overflow-hidden">

            <div
              className="bg-orange-500 h-full transition-all"
              style={{ width: `${budgetUsed}%` }}
            />

          </div>

          <p className="text-sm text-stone-500 mt-3">
            {cartError
              ? 'Cart balance unavailable'
              : `₹${remaining} remaining before delivery`}
          </p>

          <div className="mt-8 bg-white rounded-xl p-4 text-xs text-stone-500">

            <ShieldCheck
              size={22}
              className="text-green-600 mb-2"
            />

            Dietary, allergen and budget checks
            are enforced by our backend.

          </div>

        </aside>

        {/* CHAT AREA */}

        <main className="flex flex-col h-[calc(100dvh-85px)] min-h-[500px] bg-white">

          <div className="flex-1 overflow-y-auto p-5 md:p-8">

            {messages.length === 0 && (

              <div className="max-w-lg mx-auto text-center mt-12">

                <div className="inline-flex bg-orange-100 text-orange-600 p-5 rounded-3xl">
                  <Sparkles size={36} />
                </div>

                <h2 className="text-3xl font-bold text-stone-800 mt-6">
                  What are you craving?
                </h2>

                <p className="text-stone-500 mt-3">
                  Discover, order and track food through
                  a simple conversation.
                </p>

                <div className="space-y-3 mt-8">

                  {suggestions.map(suggestion => (

                    <button
                      key={suggestion}
                      onClick={() => sendMessage(suggestion)}
                      disabled={loading}
                      className="w-full border border-orange-200 rounded-xl p-4 text-left text-sm hover:bg-orange-50 transition-all"
                    >
                      {suggestion}
                    </button>

                  ))}

                </div>

              </div>

            )}

            <div className="space-y-6">

              {messages.map((message, index) => (

                <div
                  key={index}
                  className={`flex items-start gap-3 ${
                    message.role === 'user'
                      ? 'justify-end'
                      : 'justify-start'
                  }`}
                >

                  {message.role === 'assistant' && (

                    <div className="bg-orange-100 text-orange-600 rounded-xl p-2 shrink-0">
                      <Sparkles size={20} />
                    </div>

                  )}

                  <div
                    className={`max-w-[85%] rounded-2xl px-5 py-4 text-sm leading-relaxed break-words ${
                      message.role === 'user'
                        ? 'bg-orange-500 text-white'
                        : 'bg-stone-100 text-stone-800'
                    }`}
                  >

                    {message.role === 'assistant' ? (

                      <div className="[&_p]:mb-2 [&_ul]:list-disc [&_ol]:list-decimal [&_ul]:pl-5 [&_ol]:pl-5 [&_li]:mb-1">
                        <ReactMarkdown>
                          {message.content}
                        </ReactMarkdown>
                      </div>

                    ) : message.content}

                  </div>

                  {message.role === 'user' && (

                    <div className="bg-stone-200 text-stone-600 rounded-xl p-2 shrink-0">
                      <User size={20} />
                    </div>

                  )}

                </div>

              ))}

            </div>

            {loading && (

              <div className="flex items-center gap-3 text-orange-600 mt-6 text-sm">

                <LoaderCircle
                  size={22}
                  className="animate-spin"
                />

                Genie is working on your request...

              </div>

            )}

            <div ref={bottomRef} />

          </div>

          {/* MESSAGE INPUT */}

          <div className="border-t border-stone-100 p-4">

            <form
              onSubmit={handleSubmit}
              className="flex items-center gap-3 border border-orange-200 rounded-2xl p-2"
            >

              <input
                value={input}
                onChange={event => setInput(event.target.value)}
                placeholder="Ask your Genie..."
                maxLength={2000}
                disabled={loading}
                className="flex-1 min-w-0 outline-none px-3 py-3 text-sm"
              />

              <button
                type="submit"
                aria-label="Send message"
                disabled={loading || !input.trim()}
                className="bg-orange-500 hover:bg-orange-600 text-white p-3 rounded-xl disabled:opacity-50"
              >
                <Send size={20} />
              </button>

            </form>

            <p className="text-xs text-stone-400 text-center mt-3">
              Simulated orders · No real payments
            </p>

          </div>

        </main>

        {/* RIGHT SIDEBAR */}

        <aside className="bg-white border-l border-orange-100 p-5">

          <div className="flex items-center gap-2 mb-5">

            <ShoppingBag size={20} className="text-orange-500" />

            <h2 className="font-bold">
              Your Cart
            </h2>

          </div>

          {cartError ? (

            <p className="text-sm text-red-600">
              Unable to refresh cart.
            </p>

          ) : !cart ? (

            <p className="text-sm text-stone-500">
              Loading cart...
            </p>

          ) : cart.items.length === 0 ? (

            <div className="text-center py-7 text-stone-400">

              <ShoppingBag size={35} className="mx-auto mb-3" />

              <p className="text-sm">
                Your cart is empty
              </p>

            </div>

          ) : (

            <div className="space-y-3">

              {cart.items.map(item => (

                <div
                  key={item.dish_id}
                  className="bg-orange-50 rounded-xl p-3"
                >

                  <p className="font-medium text-sm">
                    {item.name}
                  </p>

                  <div className="flex justify-between mt-2 text-xs text-stone-500">

                    <span>Qty: {item.quantity}</span>

                    <span className="font-semibold text-orange-600">
                      ₹{item.total_price}
                    </span>

                  </div>

                </div>

              ))}

              <div className="flex justify-between font-bold pt-3">
                <span>Subtotal</span>
                <span>₹{cart.subtotal}</span>
              </div>

              <p className="text-xs text-stone-400">
                Delivery charges calculated at preview.
              </p>

              <button
                onClick={() => sendMessage('Preview my order')}
                disabled={loading}
                className="w-full bg-orange-500 text-white rounded-xl p-3 text-sm disabled:opacity-50"
              >
                Preview Order
              </button>

            </div>

          )}

          <hr className="my-6 border-stone-200" />

          {/* MCP ACTIVITY */}

          <div className="flex items-center gap-2 mb-4">

            <Activity size={19} className="text-orange-500" />

            <h2 className="font-bold">
              MCP Activity
            </h2>

          </div>

          {toolCalls.length === 0 && (

            <p className="text-xs text-stone-400">
              Executed MCP tools will appear here.
            </p>

          )}

          <div className="space-y-2 max-h-64 overflow-y-auto">

            {[...toolCalls].reverse().map((call, index) => (

              <div
                key={index}
                className="bg-stone-50 border border-stone-100 rounded-lg p-3 flex items-center gap-2"
              >

                {call.success ? (

                  <CheckCircle size={15} className="text-green-600 shrink-0" />

                ) : (

                  <XCircle size={15} className="text-red-500 shrink-0" />

                )}

                <span className="font-mono text-xs break-all">
                  {call.tool}
                </span>

              </div>

            ))}

          </div>

          {metrics && (

            <div className="mt-5 bg-orange-50 rounded-xl p-4">

              <p className="text-xs font-bold mb-3">
                LAST RESPONSE METRICS
              </p>

              <div className="space-y-2 text-xs text-stone-600">

                <p>Tool calls: {metrics.tool_call_count}</p>

                <p>
                  Latency: {(metrics.latency_ms / 1000).toFixed(2)}s
                </p>

                <p>Input tokens: {metrics.input_tokens}</p>

                <p>Output tokens: {metrics.output_tokens}</p>

              </div>

            </div>

          )}

        </aside>

      </div>

    </div>

  )
}

export default ChatDashboard
