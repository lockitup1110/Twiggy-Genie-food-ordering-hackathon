import { useState } from 'react'
import LandingPage from './components/LandingPage'
import Onboarding from './components/Onboarding'
import ChatDashboard from './components/ChatDashboard'

function App() {

  const [screen, setScreen] = useState('landing')
  const [profile, setProfile] = useState(null)
  const [token, setToken] = useState(null)

  function handleOnboardingComplete(userProfile, userToken) {

    setProfile(userProfile)
    setToken(userToken)
    setScreen('chat')

  }

  function handleLogout() {

    setProfile(null)
    setToken(null)
    setScreen('landing')

  }

  return (
    <>

      {screen === 'landing' && (
        <LandingPage
          onStart={() => setScreen('onboarding')}
        />
      )}

      {screen === 'onboarding' && (
        <Onboarding
          onBack={() => setScreen('landing')}
          onComplete={handleOnboardingComplete}
        />
      )}

      {screen === 'chat' && profile && token && (
        <ChatDashboard
          profile={profile}
          token={token}
          onLogout={handleLogout}
        />
      )}

    </>
  )
}

export default App