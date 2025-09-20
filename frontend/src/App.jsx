import { useState, useEffect } from 'react'
import './App.css'
import LiveKitModal from './components/LiveKitModal';

function App() {
  const [showSupport, setShowSupport] = useState(false);
  const [userInfo, setUserInfo] = useState(null);
  const [ticketInfo, setTicketInfo] = useState(null);
  const [isConnected, setIsConnected] = useState(false);

  const handleSupportClick = () => {
    setShowSupport(true);
    setIsConnected(true);
  }

  const handleDisconnect = () => {
    setShowSupport(false);
    setIsConnected(false);
  }

  const handleTicketCreated = (ticketData) => {
    setTicketInfo(ticketData);
    setShowSupport(false);
    setIsConnected(false);
  }

  const handleUserInfoUpdate = (info) => {
    setUserInfo(info);
  }

  return (
    <div className="app">
      <header className="header">
        <div className="logo">
          <span className="logo-icon">🔧</span>
          April Mini IT Help Desk
        </div>
        <div className="status-indicator">
          {isConnected ? (
            <span className="status-connected">● Live Support</span>
          ) : (
            <span className="status-offline">● Offline</span>
          )}
        </div>
      </header>

      <main>
        <section className="hero">
          <div className="hero-content">
            <h1>IT Support Made Simple</h1>
            <p>Get instant help with your IT issues - Professional support at affordable prices</p>
            
            <div className="services">
              <div className="service-item">
                <div className="service-icon">📶</div>
                <h3>Wi-Fi Issues</h3>
                <p className="price">$20</p>
                <span className="service-desc">Network connectivity problems</span>
              </div>
              <div className="service-item">
                <div className="service-icon">📧</div>
                <h3>Email Problems</h3>
                <p className="price">$15</p>
                <span className="service-desc">Password reset & login issues</span>
              </div>
              <div className="service-item">
                <div className="service-icon">💻</div>
                <h3>Laptop Performance</h3>
                <p className="price">$25</p>
                <span className="service-desc">CPU optimization & speed</span>
              </div>
              <div className="service-item">
                <div className="service-icon">🖨️</div>
                <h3>Printer Issues</h3>
                <p className="price">$10</p>
                <span className="service-desc">Power & connection problems</span>
              </div>
            </div>

            {!showSupport && !ticketInfo && (
              <button className="support-button" onClick={handleSupportClick}>
                <span className="button-icon">🎤</span>
                Start Voice Support
              </button>
            )}
          </div>
        </section>

        {userInfo && (
          <section className="user-info">
            <h3>Your Information</h3>
            <div className="info-grid">
              <div className="info-item">
                <span className="info-label">Name:</span>
                <span className="info-value">{userInfo.name}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Email:</span>
                <span className="info-value">{userInfo.email}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Phone:</span>
                <span className="info-value">{userInfo.phone}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Address:</span>
                <span className="info-value">{userInfo.address}</span>
              </div>
            </div>
          </section>
        )}

        {ticketInfo && (
          <section className="ticket-success">
            <div className="success-card">
              <div className="success-icon">✅</div>
              <h2>Ticket Created Successfully!</h2>
              <div className="ticket-details">
                <p><strong>Ticket ID:</strong> {ticketInfo.ticketId}</p>
                <p><strong>Issue:</strong> {ticketInfo.issue}</p>
                <p><strong>Price:</strong> ${ticketInfo.price}</p>
                <p><strong>Email Confirmation:</strong> Sent to {ticketInfo.email}</p>
              </div>
              <button 
                className="new-support-button" 
                onClick={() => {
                  setTicketInfo(null);
                  setUserInfo(null);
                }}
              >
                Create Another Ticket
              </button>
            </div>
          </section>
        )}
      </main>

      {showSupport && (
        <LiveKitModal 
          setShowSupport={handleDisconnect}
          onTicketCreated={handleTicketCreated}
          onUserInfoUpdate={handleUserInfoUpdate}
        />
      )}
    </div>
  )
}

export default App
