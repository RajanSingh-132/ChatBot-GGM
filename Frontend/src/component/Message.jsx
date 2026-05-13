import React, { useState } from "react";

const Message = ({ msg }) => {
  const [copied, setCopied] = useState(false);
  const isBot = msg.sender === "bot";

  const getPlainText = (html) => {
    if (typeof html !== "string") return "";
    const tmp = document.createElement("div");
    tmp.innerHTML = html;
    return (tmp.textContent || tmp.innerText || "").trim();
  };

  const handleCopy = async () => {
    const textToCopy = getPlainText(msg.text);
    if (!textToCopy) return;
    try {
      await navigator.clipboard.writeText(textToCopy);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1200);
    } catch (err) {
      console.error("Copy failed:", err);
    }
  };

  return (
    <div className={`message-wrap ${msg.sender}`}>
      <div
        className={`message ${msg.sender}`}
        dangerouslySetInnerHTML={{ __html: msg.text }}
      />
      {isBot ? (
        <button
          type="button"
          className={`copy-response-btn ${copied ? "copied" : ""}`}
          onClick={handleCopy}
          aria-label="Copy response"
          title={copied ? "Copied" : "Copy response"}
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path
              d="M16 1H6a2 2 0 0 0-2 2v12h2V3h10V1zm3 4H10a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2zm0 16h-9V7h9v14z"
              fill="currentColor"
            />
          </svg>
        </button>
      ) : null}
    </div>
  );
};

export default Message;
