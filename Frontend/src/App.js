import React, { useState } from "react";
import ChatBox from "./component/ChatBox";
import Sidebar from "./component/Sidebar";
import Header from "./component/Header";
import LoginPage from "./LoginPage";
import RegisterPage from "./RegisterPage";
import "./style.css";

const createInitialChat = () => ({
  id: Date.now(),
  title: "New Chat",
  messages: []
});

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [userName, setUserName] = useState("Rajan");
  const [authMode, setAuthMode] = useState("login");
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const [chats, setChats] = useState([createInitialChat()]);
  const [refreshTick, setRefreshTick] = useState(0);

  const [activeChatId, setActiveChatId] = useState(chats[0].id);

  /* ================= TOGGLE SIDEBAR ================= */
  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen);
  };

  /* ================= CREATE NEW CHAT ================= */
  const createNewChat = () => {
    const newChat = {
      id: Date.now(),
      title: "New Chat",
      messages: []
    };

    setChats(prev => [newChat, ...prev]);
    setActiveChatId(newChat.id);
  };

  const resetChatState = () => {
    const initialChat = createInitialChat();
    setChats([initialChat]);
    setActiveChatId(initialChat.id);
  };

  /* ================= REFRESH ACTIVE CHAT ONLY ================= */
  const refreshActiveChat = () => {
    setChats((prevChats) =>
      prevChats.map((chat) =>
        chat.id === activeChatId
          ? { ...chat, messages: [] }
          : chat
      )
    );
    setRefreshTick((prev) => prev + 1);
  };

  /* ================= LOGOUT ================= */
  const handleLogout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("token");
    localStorage.removeItem("jwt");
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("token");
    sessionStorage.removeItem("jwt");
    resetChatState();
    setIsAuthenticated(false);
    setUserName("Rajan");
    setAuthMode("login");
  };

  /* ================= ACTIVE CHAT ================= */
  const activeChat = chats.find(c => c.id === activeChatId);

  if (!isAuthenticated) {
    if (authMode === "login") {
      return (
        <LoginPage
          onLogin={(name) => {
            resetChatState();
            setUserName(name || "Rajan");
            setIsAuthenticated(true);
          }}
          onSwitchToRegister={() => setAuthMode("register")}
        />
      );
    } else {
      return (
        <RegisterPage
          onRegister={(name) => {
            setAuthMode("login");
          }}
          onSwitchToLogin={() => setAuthMode("login")}
        />
      );
    }
  }

  return (
    <div className="app-container">

      <Sidebar
        sidebarOpen={sidebarOpen}
        chats={chats}
        activeChatId={activeChatId}
        setActiveChatId={setActiveChatId}
        setChats={setChats}  
        createNewChat={createNewChat}
        onLogout={handleLogout}
        userName={userName}
      />

      <div className="main-content">

        <Header
          toggleSidebar={toggleSidebar}
          onRefreshActiveChat={refreshActiveChat}
        />

        <ChatBox
          chat={activeChat}
          chats={chats}
          setChats={setChats}
          refreshTick={refreshTick}
        />

      </div>

    </div>
  );
}

export default App;
