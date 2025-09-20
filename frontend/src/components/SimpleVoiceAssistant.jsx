import {
  useVoiceAssistant,
  BarVisualizer,
  VoiceAssistantControlBar,
  useTrackTranscription,
  useLocalParticipant,
} from "@livekit/components-react";
import { Track } from "livekit-client";
import { useEffect, useState, useCallback, useRef } from "react";
import "./SimpleVoiceAssistant.css";

const Message = ({ type, text }) => {
  return <div className="message">
    <strong className={`message-${type}`}>
      {type === "agent" ? "🤖 Agent: " : "👤 You: "}
    </strong>
    <span className="message-text">{text}</span>
  </div>;
};

const SimpleVoiceAssistant = ({ onUserInfoUpdate, onTicketCreated, isDisconnected: parentDisconnected, ticketData: apiTicketData }) => {
  const { state, audioTrack, agentTranscriptions } = useVoiceAssistant();
  const localParticipant = useLocalParticipant();
  const { segments: userTranscriptions } = useTrackTranscription({
    publication: localParticipant.microphoneTrack,
    source: Track.Source.Microphone,
    participant: localParticipant.localParticipant,
  });

  const [messages, setMessages] = useState([]);
  const [extractedInfo, setExtractedInfo] = useState({
    name: '',
    email: '',
    phone: '',
    address: '',
    issue: '',
    ticketId: '',
    price: 0
  });
  const [isDisconnected, setIsDisconnected] = useState(false);
  const [countdown, setCountdown] = useState(0);
  const messagesEndRef = useRef(null);

  // Email normalization function for spoken formats
  const normalizeSpokenEmail = (text) => {
    if (!text) return text;
    
    let normalized = text.toLowerCase().trim();
    
    // Common spoken patterns
    const replacements = {
      ' at ': '@',
      ' dot ': '.',
      'underscore': '_',
      'dash': '-',
      'hyphen': '-',
      'space': '',
      ' ': ''
    };
    
    // Apply basic replacements
    for (const [spoken, symbol] of Object.entries(replacements)) {
      normalized = normalized.replace(spoken, symbol);
    }
    
    // Handle number words
    const numberWords = {
      'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4',
      'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9'
    };
    
    for (const [word, digit] of Object.entries(numberWords)) {
      normalized = normalized.replace(word, digit);
    }
    
    // Clean up any remaining spaces
    normalized = normalized.replace(/\s+/g, '');
    
    return normalized;
  };

  // Validation functions
  const validateEmail = (email) => {
    if (!email || !email.trim()) {
      return { isValid: false, error: "Email address is required" };
    }
    
    const emailPattern = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
    if (!emailPattern.test(email.trim())) {
      return { isValid: false, error: "Please enter a valid email address (e.g., user@example.com)" };
    }
    
    if (email.length > 254) {
      return { isValid: false, error: "Email address is too long" };
    }
    
    return { isValid: true, error: null };
  };

  const validatePhone = (phone) => {
    if (!phone || !phone.trim()) {
      return { isValid: false, error: "Phone number is required" };
    }
    
    // Remove all non-digit characters for validation
    const digitsOnly = phone.replace(/[^\d]/g, '');
    
    if (digitsOnly.length < 10) {
      return { isValid: false, error: "Phone number must be at least 10 digits" };
    }
    
    if (digitsOnly.length > 15) {
      return { isValid: false, error: "Phone number cannot be longer than 15 digits" };
    }
    
    // Check for valid patterns (US phone numbers)
    if (digitsOnly.length === 10) {
      if (!/^[2-9]\d{2}[2-9]\d{6}$/.test(digitsOnly)) {
        return { isValid: false, error: "Please enter a valid 10-digit phone number" };
      }
    } else if (digitsOnly.length === 11 && digitsOnly.startsWith('1')) {
      if (!/^1[2-9]\d{2}[2-9]\d{6}$/.test(digitsOnly)) {
        return { isValid: false, error: "Please enter a valid 11-digit phone number starting with 1" };
      }
    } else {
      return { isValid: false, error: "Please enter a valid phone number (10 or 11 digits)" };
    }
    
    return { isValid: true, error: null };
  };

  const formatPhone = (phone) => {
    const digitsOnly = phone.replace(/[^\d]/g, '');
    
    if (digitsOnly.length === 10) {
      return `(${digitsOnly.slice(0, 3)}) ${digitsOnly.slice(3, 6)}-${digitsOnly.slice(6)}`;
    } else if (digitsOnly.length === 11 && digitsOnly.startsWith('1')) {
      return `+1 (${digitsOnly.slice(1, 4)}) ${digitsOnly.slice(4, 7)}-${digitsOnly.slice(7)}`;
    }
    
    return phone; // Return original if can't format
  };

  // Extract information from conversation
  const extractUserInfo = useCallback((messages) => {
    const userMessages = messages.filter(msg => msg.type === 'user');
    const agentMessages = messages.filter(msg => msg.type === 'agent');
    
    let info = {
      name: '',
      email: '',
      phone: '',
      address: '',
      issue: '',
      ticketId: '',
      price: 0
    };
    
    // Extract name and email from user messages
    userMessages.forEach(msg => {
      const text = msg.text.toLowerCase();
      
      // Extract name (look for "I'm", "my name is", etc.)
      if (text.includes("i'm") || text.includes("my name is") || text.includes("i am")) {
        const nameMatch = msg.text.match(/(?:i'm|my name is|i am)\s+([^,]+)/i);
        if (nameMatch) {
          info.name = nameMatch[1].trim();
        }
      }
      
      // Extract email with validation and normalization
      const emailMatch = msg.text.match(/([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})/);
      if (emailMatch) {
        const emailValidation = validateEmail(emailMatch[1]);
        if (emailValidation.isValid) {
          info.email = emailMatch[1].trim().toLowerCase();
        }
      } else {
        // Try to extract spoken email format
        const spokenEmailPattern = /(?:email|e-mail|my email|email address)\s+(.+)/i;
        const spokenMatch = msg.text.match(spokenEmailPattern);
        if (spokenMatch) {
          const normalizedEmail = normalizeSpokenEmail(spokenMatch[1]);
          const emailValidation = validateEmail(normalizedEmail);
          if (emailValidation.isValid) {
            info.email = normalizedEmail;
          }
        } else {
          // Try to detect spoken email patterns in the entire message
          const text = msg.text.toLowerCase();
          if (text.includes(' at ') && text.includes(' dot ')) {
            const normalizedEmail = normalizeSpokenEmail(msg.text);
            const emailValidation = validateEmail(normalizedEmail);
            if (emailValidation.isValid) {
              info.email = normalizedEmail;
            }
          }
        }
      }
      
      // Extract phone with validation
      if (text.includes("phone is") || text.includes("my phone") || text.includes("phone number")) {
        const phoneMatch = msg.text.match(/(?:phone is|my phone|phone number)\s+([0-9\s\-\(\)\.]+)/i);
        if (phoneMatch) {
          const phoneValidation = validatePhone(phoneMatch[1]);
          if (phoneValidation.isValid) {
            info.phone = formatPhone(phoneMatch[1]);
          }
        }
      } else {
        // Fallback: look for any phone number pattern
        const phoneMatch = msg.text.match(/(\d{3}[-.]?\d{3}[-.]?\d{4}|\d{10})/);
        if (phoneMatch) {
          const phoneValidation = validatePhone(phoneMatch[1]);
          if (phoneValidation.isValid) {
            info.phone = formatPhone(phoneMatch[1]);
          }
        }
      }
      
      // Extract address (look for "address is" or similar)
      if (text.includes("address is") || text.includes("my address") || text.includes("address")) {
        const addressMatch = msg.text.match(/(?:address is|my address|address)\s+(.+)/i);
        if (addressMatch) {
          info.address = addressMatch[1].trim();
        }
      }
      
      // Extract issue type from user messages
      if (text.includes("wifi") || text.includes("wi-fi") || text.includes("internet") || text.includes("network")) {
        info.issue = "Wi-Fi Issues";
        info.price = 20;
      } else if (text.includes("email") || text.includes("password") || text.includes("login")) {
        info.issue = "Email Problems";
        info.price = 15;
      } else if (text.includes("laptop") || text.includes("slow") || text.includes("performance") || text.includes("computer")) {
        info.issue = "Laptop Performance";
        info.price = 25;
      } else if (text.includes("printer") || text.includes("print")) {
        info.issue = "Printer Issues";
        info.price = 10;
      }
    });
    
    // Extract ticket ID and confirmation from agent messages
    agentMessages.forEach(msg => {
      const ticketMatch = msg.text.match(/ticket[^a-zA-Z]*([A-Z0-9-]+)/i);
      if (ticketMatch) {
        info.ticketId = ticketMatch[1];
      }
      
      // Check for confirmation message
      if (msg.text.includes("confirmation number") || msg.text.includes("ticket created")) {
        const confirmMatch = msg.text.match(/confirmation number is ([A-Z0-9-]+)/i);
        if (confirmMatch) {
          info.ticketId = confirmMatch[1];
        }
      }
    });
    
    // Only update if there's new information
    setExtractedInfo(prevInfo => {
      const hasChanges = Object.keys(info).some(key => 
        info[key] !== prevInfo[key] && info[key] !== ''
      );
      
      if (hasChanges) {
        // Notify parent components
        if (info.name && info.email && info.phone && info.address) {
          onUserInfoUpdate({
            name: info.name,
            email: info.email,
            phone: info.phone,
            address: info.address
          });
        }
        
        // Check if ticket was created
        if (info.ticketId && info.name && info.email) {
          onTicketCreated({
            ticketId: info.ticketId,
            issue: info.issue,
            price: info.price,
            email: info.email,
            name: info.name
          });
        }
        
        return info;
      }
      
      return prevInfo;
    });
  }, [onUserInfoUpdate, onTicketCreated]);

  useEffect(() => {
    const allMessages = [
      ...(agentTranscriptions?.map((t) => ({ ...t, type: "agent" })) ?? []),
      ...(userTranscriptions?.map((t) => ({ ...t, type: "user" })) ?? []),
    ].sort((a, b) => a.firstReceivedTime - b.firstReceivedTime);
    setMessages(allMessages);
    
    // Extract information whenever messages change
    if (allMessages.length > 0) {
      extractUserInfo(allMessages);
    }
  }, [agentTranscriptions, userTranscriptions, extractUserInfo]);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ 
        behavior: 'smooth',
        block: 'end'
      });
    }
  }, [messages]);

  // Only show disconnection notification when explicitly triggered
  // This will be called from the parent component when LiveKit room disconnects

  // Show disconnection notification
  if (isDisconnected || parentDisconnected) {
    // Use API data if available, otherwise fall back to extracted data
    const displayData = apiTicketData || extractedInfo;
    
    return (
      <div className="disconnection-notification">
        <div className="notification-content">
          <div className="notification-icon">✅</div>
          <h2>Ticket Created Successfully!</h2>
          <p>The agent has completed your request and disconnected.</p>
          <div className="notification-details">
            {displayData.ticketId && (
              <div className="ticket-highlight">
                <p><strong>Ticket ID:</strong> <span className="ticket-id">{displayData.ticketId}</span></p>
              </div>
            )}
            {displayData.email && (
              <p><strong>Confirmation Email:</strong> {displayData.email}</p>
            )}
            {displayData.issue && (
              <p><strong>Issue:</strong> {displayData.issue}</p>
            )}
            {displayData.price > 0 && (
              <p><strong>Service Fee:</strong> ${displayData.price}</p>
            )}
            {displayData.name && (
              <p><strong>Customer:</strong> {displayData.name}</p>
            )}
          </div>
          <div className="notification-footer">
            <p>You will receive a confirmation email shortly.</p>
            {countdown > 0 && (
              <p className="countdown-text">
                Returning to home page in {countdown} seconds...
              </p>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="voice-assistant-container">
      <div className="visualizer-container">
        <BarVisualizer state={state} barCount={7} trackRef={audioTrack} />
        <div className="status-indicator">
          <div className={`status-dot ${state === 'listening' ? 'listening' : state === 'speaking' ? 'speaking' : 'idle'}`}></div>
          <span className="status-text">
            {state === 'listening' ? 'Listening...' : 
             state === 'speaking' ? 'Agent Speaking...' : 
             'Ready'}
          </span>
        </div>
      </div>
      <div className="control-section">
        <div className="custom-control-bar">
          <div className="mic-control">
            <VoiceAssistantControlBar />
          </div>
          <button 
            className="disconnect-button"
            onClick={async () => {
              console.log("Manual disconnect clicked");
              
              // Set disconnection state to show the modal
              setIsDisconnected(true);
              
              // Call API to get latest ticket
              try {
                const response = await fetch('/api/getLatestTicket');
                if (response.ok) {
                  const ticketData = await response.json();
                  console.log("Latest ticket data:", ticketData);
                  
                  // Update extracted info with API data
                  setExtractedInfo(prevInfo => ({
                    ...prevInfo,
                    ...ticketData,
                    ticketId: ticketData.ticketId
                  }));
                  
                  // Call the ticket created callback
                  onTicketCreated(ticketData);
                } else {
                  console.log("No ticket found");
                  onTicketCreated(null);
                }
              } catch (error) {
                console.error("Error fetching ticket:", error);
                onTicketCreated(null);
              }
              
              // Start countdown timer
              setCountdown(5);
              const countdownInterval = setInterval(() => {
                setCountdown(prev => {
                  if (prev <= 1) {
                    clearInterval(countdownInterval);
                    console.log("Auto-closing after 5 seconds");
                    // Reset disconnection state and call parent callback
                    setIsDisconnected(false);
                    onTicketCreated(null); // This will trigger the parent to close
                    return 0;
                  }
                  return prev - 1;
                });
              }, 1000);
            }}
          >
            🎫 End Session & Get Ticket
          </button>
        </div>
        <div className="conversation">
          <div className="conversation-header">
            <h3>💬 Live Conversation</h3>
            <div className="conversation-stats">
              <span>{messages.length} messages</span>
            </div>
          </div>
          <div className="messages-container">
            {messages.map((msg, index) => (
              <Message key={msg.id || index} type={msg.type} text={msg.text} />
            ))}
            <div ref={messagesEndRef} />
          </div>
        </div>
      </div>
    </div>
  );
};

export default SimpleVoiceAssistant;
