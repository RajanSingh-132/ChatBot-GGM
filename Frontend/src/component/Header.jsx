import React from "react";

function Header({ toggleSidebar, onRefreshActiveChat }) {
  return (
    <div className="header">
      <button className="toggle-btn" onClick={toggleSidebar}>
        ☰
      </button>

      <h2>AI Chatbot</h2>

      <button
        type="button"
        className="refresh-btn"
        onClick={onRefreshActiveChat}
      >
        Refresh
      </button>
    </div>
  );
}

export default Header;
