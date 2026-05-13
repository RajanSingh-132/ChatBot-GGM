import axios from "axios";

const BASE_URL =
  import.meta.env.VITE_BACKEND_URL ||
  "http://127.0.0.1:8000";

const apiClient = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
});

apiClient.interceptors.request.use(
  (config) => {
    config.metadata = { startTime: Date.now() };
    const method = (config.method || "get").toUpperCase();
    console.info(`[API ROUTE] ${method} ${config.url}`);
    return config;
  },
  (error) => Promise.reject(error)
);

apiClient.interceptors.response.use(
  (response) => {
    const method = (response.config?.method || "get").toUpperCase();
    const route = response.config?.url || "";
    const startTime = response.config?.metadata?.startTime || Date.now();
    const duration = Date.now() - startTime;
    console.info(`[API OK] ${method} ${route} -> ${response.status} (${duration}ms)`);
    return response;
  },
  (error) => {
    const method = (error.config?.method || "get").toUpperCase();
    const route = error.config?.url || "";
    const status = error?.response?.status || "NETWORK";

    if (status === 404) {
      console.warn(`[API ROUTE MISS] ${method} ${route} -> 404`);
    } else {
      console.error(
        `[API ERROR] ${method} ${route} -> ${status}`,
        error?.response?.data || error.message
      );
    }

    return Promise.reject(error);
  }
);

const getTokenFromData = (data) =>
  data?.access_token ||
  data?.token ||
  data?.jwt ||
  data?.data?.access_token ||
  data?.data?.token ||
  data?.data?.jwt ||
  "";

const saveToken = (token) => {
  if (!token) return;
  localStorage.setItem("access_token", token);
  localStorage.setItem("token", token);
};

const getAuthHeaders = () => {
  const token =
    localStorage.getItem("access_token") ||
    localStorage.getItem("token") ||
    localStorage.getItem("jwt") ||
    sessionStorage.getItem("access_token") ||
    sessionStorage.getItem("token") ||
    "";

  return token ? { Authorization: `Bearer ${token}` } : {};
};

export const sendMessage = async (message) => {
  try {
    const res = await apiClient.post(
      "/chat",
      message,
      {
        headers: {
          "Content-Type": "application/json",
          ...getAuthHeaders(),
        },
      }
    );
    return res.data;

  } catch (error) {
    console.error(
      `[API ERROR] POST /chat -> ${error?.response?.status || "NETWORK"}`,
      error?.response?.data || error.message
    );

    console.error(
      "API ERROR:",
      error?.response?.data || error.message
    );

    return {
      response:
        error?.response?.status === 401
          ? "Unauthorized. Please login again."
          : "⚠️ Unable to reach AI server.",
    };
  }
};

export const uploadPdf = async (file, sourceName = "") => {
  try {
    const formData = new FormData();
    formData.append("file", file);
    if (sourceName.trim()) {
      formData.append("source_name", sourceName.trim());
    }

    const res = await apiClient.post("/rag/upload", formData, {
      headers: {
        ...getAuthHeaders(),
      },
      // PDF parsing + embedding can take longer than normal chat calls.
      timeout: 300000,
    });

    return { success: true, data: res.data };
  } catch (error) {
    const isTimeout =
      error?.code === "ECONNABORTED" ||
      String(error?.message || "").toLowerCase().includes("timeout");

    if (isTimeout) {
      return {
        success: false,
        error:
          "Upload is taking longer than expected. Please wait a bit and try again.",
      };
    }

    return {
      success: false,
      error:
        error?.response?.data?.detail ||
        "PDF upload failed. Please try again.",
    };
  }
};

export const getUploadedPdfs = async () => {
  try {
    const res = await apiClient.get("/rag/uploads", {
      headers: {
        ...getAuthHeaders(),
      },
    });
    return { success: true, data: res.data };
  } catch (error) {
    return {
      success: false,
      error:
        error?.response?.data?.detail ||
        "Failed to fetch uploaded PDFs.",
    };
  }
};

export const sendPdfMessage = async ({ message, source, top_k = 5 }) => {
  try {
    const res = await apiClient.post(
      "/rag/chat",
      { message, source, top_k },
      {
        headers: {
          "Content-Type": "application/json",
          ...getAuthHeaders(),
        },
      }
    );
    return res.data;
  } catch (error) {
    return {
      response:
        error?.response?.data?.detail ||
        "Unable to answer from uploaded PDF.",
    };
  }
};

export const registerUser = async (userData) => {
  const registerPaths = ["/auth/register", "/register"];

  try {
    for (const path of registerPaths) {
      try {
        const res = await apiClient.post(path, userData);
        saveToken(getTokenFromData(res.data));

        return {
          success: true,
          data: res.data,
        };
      } catch (error) {
        if (error?.response?.status !== 404) {
          throw error;
        }
      }
    }

    return {
      success: false,
      error: "Registration route not found. Check backend register endpoint path.",
    };

  } catch (error) {
    console.error(
      "REGISTER ERROR:",
      error?.response?.data || error.message
    );

    return {
      success: false,
      error:
        error?.response?.data?.error ||
        error?.response?.data?.detail ||
        "Registration failed. Please try again.",
    };
  }
};

export const loginUser = async (credentials) => {
  const loginPaths = ["/auth/login", "/login"];

  try {
    for (const path of loginPaths) {
      try {
        const res = await apiClient.post(path, credentials);
        saveToken(getTokenFromData(res.data));

        return {
          success: true,
          data: res.data,
        };
      } catch (error) {
        if (error?.response?.status !== 404) {
          throw error;
        }
      }
    }

    return {
      success: false,
      error: "Login route not found. Check backend login endpoint path.",
    };

  } catch (error) {
    console.error(
      "LOGIN ERROR:",
      error?.response?.data || error.message
    );

    return {
      success: false,
      error:
        error?.response?.data?.error ||
        error?.response?.data?.detail ||
        "Login failed. Please check your credentials.",
    };
  }
};
