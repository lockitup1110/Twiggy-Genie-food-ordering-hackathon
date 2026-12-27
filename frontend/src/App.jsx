import { useState } from 'react'
import LandingPage from './components/LandingPage'
import Onboarding from './components/Onboarding'
import ChatDashboard from './components/ChatDashboard'
import AccountAccess from './components/AccountAccess'

function App() {

  const [screen, setScreen] = useState('landing')
  const [profile, setProfile] = useState(null)
  const [token, setToken] = useState(null)

  function handleOnboardingComplete(userProfile, userToken) {

    setProfile(userProfile)
    setToken(userToken)
    setScreen('chat')

  }

  async function handleLogout() {

    const currentToken = token

    setProfile(null)
    setToken(null)
    setScreen('landing')

    if (currentToken) {

      try {

        await fetch('/api/auth/logout', {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${currentToken}`
          }
        })

      } catch {

        // The local session is cleared even if the server is unreachable.

      }
    }
  }

  return (
    <>

      {screen === 'landing' && (
        <LandingPage
          onStart={() => setScreen('account')}
        />
      )}

      {screen === 'account' && (
        <AccountAccess
          onBack={() => setScreen('landing')}
          onGuest={() => setScreen('onboarding')}
          onComplete={handleOnboardingComplete}
        />
      )}

      {screen === 'onboarding' && (
        <Onboarding
          onBack={() => setScreen('account')}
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