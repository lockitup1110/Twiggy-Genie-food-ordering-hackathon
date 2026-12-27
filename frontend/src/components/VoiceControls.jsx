import { useEffect, useRef, useState } from 'react'
import { Mic, MicOff, Volume2, VolumeX } from 'lucide-react'

export default function VoiceControls({
  onTranscript,
  lastReply,
  disabled
}) {

  const [language, setLanguage] = useState('en-IN')
  const [listening, setListening] = useState(false)
  const [speaking, setSpeaking] = useState(false)
  const [error, setError] = useState('')

  const recognitionRef = useRef(null)
  const speechRef = useRef(null)

  const Recognition =
    window.SpeechRecognition ||
    window.webkitSpeechRecognition

  const speechSupported =
    'speechSynthesis' in window &&
    'SpeechSynthesisUtterance' in window

  useEffect(() => {

    return () => {

      const recognition = recognitionRef.current
      recognitionRef.current = null
      recognition?.abort()

      speechRef.current = null
      window.speechSynthesis?.cancel()

    }

  }, [])

  useEffect(() => {

    if (disabled && recognitionRef.current) {

      const recognition = recognitionRef.current
      recognitionRef.current = null
      recognition.abort()
      setListening(false)

    }

  }, [disabled])

  function toggleMicrophone() {

    setError('')

    if (!Recognition) {
      setError('Voice input is unavailable in this browser. You can still type.')
      return
    }

    if (recognitionRef.current) {
      recognitionRef.current.stop()
      return
    }

    window.speechSynthesis?.cancel()
    setSpeaking(false)

    const recognition = new Recognition()

    recognition.lang = language
    recognition.continuous = false
    recognition.interimResults = false
    recognition.maxAlternatives = 1

    recognitionRef.current = recognition

    recognition.onstart = () => {
      setListening(true)
    }

    recognition.onresult = event => {

      if (recognitionRef.current !== recognition) return

      const transcript = Array.from(event.results)
        .map(result => result[0].transcript)
        .join(' ')

      onTranscript(transcript)

    }

    recognition.onerror = event => {

      if (recognitionRef.current !== recognition) return

      const errors = {
        'not-allowed': 'Please allow microphone access.',
        'no-speech': 'No speech detected. Try again.',
        'network': 'Speech recognition is temporarily unavailable.',
        'audio-capture': 'No microphone was detected.'
      }

      if (event.error !== 'aborted') {
        setError(
          errors[event.error] ||
          'Voice recognition failed. Please try typing instead.'
        )
      }

    }

    recognition.onend = () => {

      if (recognitionRef.current === recognition) {
        recognitionRef.current = null
        setListening(false)
      }

    }

    try {

      recognition.start()

    } catch {

      recognitionRef.current = null
      setListening(false)
      setError('Unable to start your microphone.')

    }

  }

  function toggleSpeech() {

    if (!speechSupported || !lastReply) return

    if (speaking) {

      window.speechSynthesis.cancel()
      speechRef.current = null
      setSpeaking(false)

      return
    }

    const cleaned = lastReply.replace(/[*#`_]/g, '')

    const utterance = new SpeechSynthesisUtterance(cleaned)

    utterance.lang = language
    utterance.rate = 0.95

    utterance.onend = () => {
      speechRef.current = null
      setSpeaking(false)
    }

    utterance.onerror = () => {
      speechRef.current = null
      setSpeaking(false)
    }

    speechRef.current = utterance

    window.speechSynthesis.cancel()
    setSpeaking(true)
    window.speechSynthesis.speak(utterance)

  }

  return (

    <div className="mb-2 space-y-1">

      <div className="flex items-center flex-wrap gap-2">

        <button
          type="button"
          onClick={toggleMicrophone}
          disabled={disabled || !Recognition}
          aria-label={listening ? 'Stop microphone' : 'Start voice input'}
          className={`flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold disabled:opacity-40 ${
            listening
              ? 'bg-red-100 text-red-700 animate-pulse'
              : 'bg-orange-50 text-orange-700'
          }`}
        >

          {listening ? <MicOff size={16} /> : <Mic size={16} />}

          {listening ? 'Listening...' : 'Speak'}

        </button>

        <select
          aria-label="Voice language"
          value={language}
          disabled={listening || disabled}
          onChange={event => setLanguage(event.target.value)}
          className="rounded-xl border border-stone-200 bg-white px-2 py-2 text-xs text-stone-600"
        >
          <option value="en-IN">English (India)</option>
          <option value="hi-IN">Hindi</option>
        </select>

        <button
          type="button"
          disabled={!lastReply || !speechSupported}
          onClick={toggleSpeech}
          className="flex items-center gap-2 rounded-xl bg-stone-100 text-stone-700 px-3 py-2 text-xs font-semibold disabled:opacity-40"
        >

          {speaking
            ? <VolumeX size={16} />
            : <Volume2 size={16} />}

          {speaking ? 'Stop reading' : 'Read reply'}

        </button>

      </div>

      <p className="text-[10px] text-stone-500">
        Voice input may use your browser's speech service.
        Review the transcript before sending.
      </p>

      {error && (
        <p role="alert" className="text-xs text-red-600">
          {error}
        </p>
      )}

    </div>

  )

}