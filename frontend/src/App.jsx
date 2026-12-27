import { useState } from 'react'
import LandingPage from './components/LandingPage'
import Onboarding from './components/Onboarding'
import ChatDashboard from './components/ChatDashboard'
import AccountAccess from './components/AccountAccess'
import GroupOrdering from './components/GroupOrdering'

function App() {

  const [inviteCode, setInviteCode] = useState(
    () => new URLSearchParams(
      window.location.hash.slice(1)
    ).get('group')
  )

  const [screen, setScreen] = useState(
    () => inviteCode ? 'account' : 'landing'
  )

  const [profile, setProfile] = useState(null)
  const [token, setToken] = useState(null)
  const [chatVersion, setChatVersion] = useState(0)

  function handleOnboardingComplete(userProfile, userToken) {
    setProfile(userProfile)
    setToken(userToken)
    setScreen(inviteCode ? 'group' : 'chat')
  }

  function clearInvite() {
    setInviteCode(null)

    window.history.replaceState(
      null, '',
      window.location.pathname + window.location.search
    )
  }

  async function handleLogout() {

    const currentToken = token

    setProfile(null)
    setToken(null)
    clearInvite()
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
        // Local session is already cleared.
      }
    }
  }

  return (
    <>
      {screen === 'landing' && (
        <LandingPage onStart={() => setScreen('account')} />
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

      {profile && token && (
        <>
          <div style={{ display: screen === 'chat' ? 'block' : 'none' }}>
            <ChatDashboard
              key={chatVersion}
              profile={profile}
              token={token}
              onLogout={handleLogout}
              onGroup={() => setScreen('group')}
            />
          </div>

          <div style={{ display: screen === 'group' ? 'block' : 'none' }}>
            <GroupOrdering
              profile={profile}
              token={token}
              active={screen === 'group'}
              inviteCode={inviteCode}
              onInviteUsed={clearInvite}
              onBack={() => setScreen('chat')}
              onCheckout={() => {
                setChatVersion(previous => previous + 1)
                setScreen('chat')
              }}
            />
          </div>
        </>
      )}
    </>
  )
}

export default App
