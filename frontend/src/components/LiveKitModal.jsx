import { useState, useCallback, useEffect } from "react";
import { LiveKitRoom, RoomAudioRenderer } from "@livekit/components-react";
import "@livekit/components-styles";
import SimpleVoiceAssistant from "./SimpleVoiceAssistant";

const LiveKitModal = ({ setShowSupport, onTicketCreated, onUserInfoUpdate }) => {
  const [token, setToken] = useState(null);
  const [isConnecting, setIsConnecting] = useState(true);
  const [userInfo, setUserInfo] = useState({});
  const [ticketData, setTicketData] = useState(null);
  const [isDisconnected, setIsDisconnected] = useState(false);

  const getToken = useCallback(async () => {
    try {
      console.log("Getting token for anonymous user...");
      const response = await fetch(`/api/getToken?name=Anonymous`);
      const token = await response.text();
      setToken(token);
      setIsConnecting(false);
    } catch (error) {
      console.error("Error getting token:", error);
      setIsConnecting(false);
    }
  }, []);

  useEffect(() => {
    getToken();
  }, [getToken]);

  const handleDisconnected = async () => {
    console.log("Agent disconnected from LiveKit room");
    
    // Show disconnection notification in the voice assistant
    setIsDisconnected(true);
    
    // Try to get ticket information from the API
    try {
      console.log("Fetching latest ticket from API...");
      const response = await fetch('/api/getLatestTicket');
      
      if (response.ok) {
        const ticketData = await response.json();
        console.log("Latest ticket data:", ticketData);
        
        // Update ticket data with API response
        setTicketData(ticketData);
        
        // After showing the notification, close the modal and show ticket info
        setTimeout(() => {
          onTicketCreated(ticketData);
          setShowSupport(false);
        }, 3000); // Give time to show the disconnection notification
      } else {
        console.log("No ticket found or API error:", response.status);
        
        // Fallback to extracted data or user info
        setTimeout(() => {
          if (ticketData) {
            onTicketCreated(ticketData);
          } else if (Object.keys(userInfo).length > 0) {
            onUserInfoUpdate(userInfo);
          }
          setShowSupport(false);
        }, 3000);
      }
    } catch (error) {
      console.error("Error fetching ticket data:", error);
      
      // Fallback to extracted data or user info
      setTimeout(() => {
        if (ticketData) {
          onTicketCreated(ticketData);
        } else if (Object.keys(userInfo).length > 0) {
          onUserInfoUpdate(userInfo);
        }
        setShowSupport(false);
      }, 3000);
    }
  };

  const handleUserInfoUpdate = (info) => {
    setUserInfo(info);
    onUserInfoUpdate(info);
  };

  const handleTicketCreated = (ticket) => {
    console.log("Ticket created callback:", ticket);
    setTicketData(ticket);
    
    // If ticket data is available, show it immediately
    if (ticket) {
      onTicketCreated(ticket);
      setShowSupport(false);
    } else {
      // If ticket is null, it means we want to close the modal
      console.log("Closing modal due to null ticket");
      setShowSupport(false);
    }
  };

  return (
    <div className="modal-overlay">
      <div className="modal-content">
        <div className="support-room">
          {isConnecting ? (
            <div className="loading-container">
              <div className="loading-spinner"></div>
              <h2>Connecting to IT Support...</h2>
              <p>Please wait while we connect you to our voice assistant</p>
            </div>
          ) : token ? (
            <LiveKitRoom
              serverUrl={import.meta.env.VITE_LIVEKIT_URL}
              token={token}
              connect={true}
              video={false}
              audio={true}
              onDisconnected={handleDisconnected}
            >
              <RoomAudioRenderer />
              <SimpleVoiceAssistant 
                onUserInfoUpdate={handleUserInfoUpdate}
                onTicketCreated={handleTicketCreated}
                isDisconnected={isDisconnected}
                ticketData={ticketData}
              />
            </LiveKitRoom>
          ) : (
            <div className="error-container">
              <h2>Connection Failed</h2>
              <p>Unable to connect to IT Support. Please try again.</p>
              <button onClick={() => setShowSupport(false)}>Close</button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default LiveKitModal;
