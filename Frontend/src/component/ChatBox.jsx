import React, { useEffect, useRef, useState } from "react";
import { sendMessage, sendPdfMessage, uploadPdf } from "../api";
import Message from "./Message";

const ChatBox = ({ chat, chats, setChats, refreshTick = 0 }) => {

  const [input, setInput] = useState("");
  const [isListening, setIsListening] = useState(false);
  const [selectedSource, setSelectedSource] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState("");
  const messagesEndRef = useRef(null);
  const recognitionRef = useRef(null);
  const fileInputRef = useRef(null);

  

  // Auto scroll to bottom
  useEffect(() => {
    scrollToBottom();
  }, [chat.messages]);

  useEffect(() => {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) return;

    const recognition = new SpeechRecognition();
    recognition.lang = "en-US";
    recognition.interimResults = false;
    recognition.continuous = false;

    recognition.onresult = (event) => {
      let transcript = "";

      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        if (event.results[i].isFinal) {
          transcript += event.results[i][0].transcript;
        }
      }

      if (transcript.trim()) {
        setInput((prev) => {
          const current = prev.trim();
          return current ? `${current} ${transcript.trim()}` : transcript.trim();
        });
      }
    };

    recognition.onerror = () => {
      setIsListening(false);
    };

    recognition.onend = () => {
      setIsListening(false);
    };

    recognitionRef.current = recognition;

    return () => {
      recognition.stop();
      recognitionRef.current = null;
    };
  }, []);

  useEffect(() => {
    setInput("");
    setUploadMessage("");
    setSelectedSource("");
    setUploading(false);

    const recognition = recognitionRef.current;
    if (recognition) {
      recognition.stop();
      setIsListening(false);
    }
  }, [chat?.id, refreshTick]);

  if (!chat) return null;

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  const handleSend = async () => {
    const messageText = input.trim();
    if (!messageText) return;

    setInput("");

    const userMessage = {
      sender: "user",
      text: messageText
    };

    const updatedMessages = [...chat.messages, userMessage];
    updateChatMessages(updatedMessages);

    try {
      const res = selectedSource
        ? await sendPdfMessage({
            message: messageText,
            source: selectedSource,
          })
        : await sendMessage({
            user_id: "user123",
            message: messageText
          });

      const botMessage = {
        sender: "bot",
        text: res.response || res
      };

      updateChatMessages([...updatedMessages, botMessage]);

    } catch (err) {
      console.error(err);
    }
  };

  const updateChatMessages = (messages) => {
    const updatedChats = chats.map(c =>
      c.id === chat.id ? { ...c, messages } : c
    );

    setChats(updatedChats);
  };

  // ENTER KEY SEND
  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      e.stopPropagation();
      handleSend();
    }
  };

  const handlePickFile = () => {
    fileInputRef.current?.click();
  };

  const handleFileSelected = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;

    setUploading(true);
    setUploadMessage("Uploading PDF...");

    const uploadResult = await uploadPdf(file);
    if (!uploadResult.success) {
      setUploadMessage(uploadResult.error || "Upload failed.");
      setUploading(false);
      return;
    }

    const source =
      uploadResult.data?.source ||
      uploadResult.data?.data?.source ||
      "";
    const label =
      uploadResult.data?.display_name ||
      uploadResult.data?.data?.display_name ||
      file.name.replace(/\.[^.]+$/, "") ||
      "Uploaded PDF";
    setUploadMessage(`Uploaded "${label}".`);
    if (source) {
      setSelectedSource(source);
    }
    setUploading(false);
  };

  const handleActionButton = () => {
    const hasText = input.trim().length > 0;
    if (hasText) {
      handleSend();
      return;
    }

    const recognition = recognitionRef.current;
    if (!recognition) return;

    if (isListening) {
      recognition.stop();
      setIsListening(false);
      return;
    }

    try {
      recognition.start();
      setIsListening(true);
    } catch (error) {
      setIsListening(false);
      console.error(error);
    }
  };

  const hasText = input.trim().length > 0;

  return (
    <div className="chat-container">
      <input
        ref={fileInputRef}
        type="file"
        accept=".pdf,application/pdf"
        onChange={handleFileSelected}
        style={{ display: "none" }}
      />

      {/* Messages */}
      <div className="chat-box">
        {chat.messages.map((msg, index) => (
          <Message key={index} msg={msg} />
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="input-box">
        {uploadMessage ? <div className="upload-status">{uploadMessage}</div> : null}
        <div className="input-row">
          <button
            type="button"
            className="upload-icon-btn"
            onClick={handlePickFile}
            disabled={uploading}
            aria-label={uploading ? "Uploading PDF" : "Upload PDF"}
            title={uploading ? "Uploading PDF..." : "Upload PDF"}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path
                d="M5 20h14v-2H5v2zm7-17-7 7h4v6h6v-6h4l-7-7z"
                fill="currentColor"
              />
            </svg>
          </button>
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type your prompt here..."
            rows={1}
          />
          <button
            className={`action-btn ${hasText ? "send-mode" : "voice-mode"} ${isListening ? "listening" : ""}`}
            onClick={handleActionButton}
            aria-label={hasText ? "Send message" : "Voice input"}
            title={hasText ? "Send" : isListening ? "Stop voice input" : "Start voice input"}
          >
            {hasText ? (
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path
                  d="M3.4 20.4L21.8 12 3.4 3.6 3.3 10.7l12.4 1.3-12.4 1.3.1 7.1z"
                  fill="currentColor"
                />
              </svg>
            ) : (
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path
                  d="M12 15.5a3.8 3.8 0 0 0 3.8-3.8V7.8A3.8 3.8 0 0 0 12 4a3.8 3.8 0 0 0-3.8 3.8v3.9a3.8 3.8 0 0 0 3.8 3.8zm6.3-3.8a.9.9 0 1 0-1.8 0A4.5 4.5 0 0 1 12 16.2a4.5 4.5 0 0 1-4.5-4.5.9.9 0 1 0-1.8 0 6.3 6.3 0 0 0 5.4 6.2V20H9.4a.9.9 0 1 0 0 1.8h5.2a.9.9 0 0 0 0-1.8h-1.7v-2.1a6.3 6.3 0 0 0 5.4-6.2z"
                  fill="currentColor"
                />
              </svg>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

export default ChatBox;
