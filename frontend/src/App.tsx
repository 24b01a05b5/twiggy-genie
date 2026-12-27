
import { useEffect, useRef, useState } from "react";
import {
  Sparkles, ShoppingBag, MapPin, Send,
  Compass, MessageCircle, Package,
  UserCircle, ShieldCheck, ArrowRight,
  Star, Plus, Minus, Trash2, Utensils,
  Zap, Menu, X, LoaderCircle,
  CheckCircle2, AlertCircle, Clock,
  Activity, Bot, Mic, MicOff
} from "lucide-react";

import { motion } from "framer-motion";
import api from "./api";
import "./App.css";

// ==================== TYPES ====================

type Restaurant = {
  id: string;
  name: string;
  cuisine: string | string[];
  rating: number;
  price_band: number;
};

type Dish = {
  id: string;
  name: string;
  price: number;
  veg_type: string;
  rating: number;
  prep_minutes: number;
};

type CartItem = {
  dish_id: string;
  name: string;
  quantity: number;
  price: number;
  subtotal: number;
};

type ToolTrace = {
  tool: string;
  duration_ms: number;
  success: boolean;
};

type Metrics = {
  model: string;
  latency_ms: number;
  tool_calls: number;
  input_tokens: number;
  output_tokens: number;
};

type Preview = {
  confirmation_id: string;
  total: number;
  eta_minutes: number | null;
  requires_extra_confirmation: boolean;
  items?: CartItem[];
};

type Order = {
  order_id: string;
  status: string;
  eta_minutes?: number;
};

type Message = {
  role: "user" | "assistant";
  text: string;
  trace?: ToolTrace[];
  metrics?: Metrics;
};

type ChatResponse = {
  reply: string;
  tool_trace: ToolTrace[];
  pending_confirmation: Preview | null;
  metrics: Metrics;
};

// ==================== CONSTANTS ====================

const cities = [
  "Hyderabad",
  "Bengaluru",
  "Mumbai",
  "Delhi",
  "Chennai",
  "Pune"
];

const suggestions = [
  {
    emoji: "🍛",
    title: "Biryani",
    text: "Find biryani that matches my dietary preferences and budget."
  },
  {
    emoji: "🥗",
    title: "Veg meals",
    text: "Recommend vegetarian meals within my budget."
  },
  {
    emoji: "🍕",
    title: "Pizza",
    text: "Find pizza options suitable for my preferences."
  },
  {
    emoji: "🍜",
    title: "Chinese",
    text: "Recommend Chinese food within my budget."
  }
];

const toolLabels: Record<string, string> = {
  search_restaurants: "Searching restaurants",
  get_menu: "Checking restaurant menu",
  add_to_cart: "Updating your cart",
  view_cart: "Reviewing your cart",
  preview_order: "Preparing order preview",
  place_order: "Placing confirmed order",
  track_order: "Tracking your order",
  cancel_order: "Cancelling your order"
};

const navigation = [
  {
    id: "chat",
    label: "Genie Chat",
    icon: MessageCircle
  },
  {
    id: "explore",
    label: "Explore Food",
    icon: Compass
  },
  {
    id: "orders",
    label: "My Orders",
    icon: Package
  },
  {
    id: "profile",
    label: "My Profile",
    icon: UserCircle
  }
];

const stages = [
  "PLACED",
  "ACCEPTED",
  "PREPARING",
  "OUT_FOR_DELIVERY",
  "DELIVERED"
];

// ==================== MESSAGE FORMATTING ====================

function formatMessage(text: string) {
  return text.split("\n").map((line, index) => (
    <div
      key={index}
      style={{
        minHeight: line.trim() ? undefined : 8,
        lineHeight: 1.7
      }}
    >
      {line.split(/(\*\*[^*]+\*\*)/g).map((part, i) =>
        part.startsWith("**") && part.endsWith("**") ? (
          <strong key={i}>{part.slice(2, -2)}</strong>
        ) : (
          <span key={i}>{part}</span>
        )
      )}
    </div>
  ));
}

// ==================== MAIN APP ====================

function App() {

  const [page, setPage] = useState("chat");

  const [city, setCity] = useState("Hyderabad");
  const [diet, setDiet] = useState("veg");
  const [budget, setBudget] = useState(500);
  const [allergens, setAllergens] = useState("");

  const [address, setAddress] = useState("");
  const [lat, setLat] = useState("");
  const [lng, setLng] = useState("");

  const [ready, setReady] = useState(false);

  const [restaurants, setRestaurants] =
    useState<Restaurant[]>([]);

  const [selected, setSelected] =
    useState<Restaurant | null>(null);

  const [dishes, setDishes] =
    useState<Dish[]>([]);

  const [cart, setCart] =
    useState<CartItem[]>([]);

  const [total, setTotal] = useState(0);
  const [input, setInput] = useState("");
  const [listening, setListening] = useState(false);
  const [voiceLang, setVoiceLang] = useState("en-IN");
  const [voiceError, setVoiceError] = useState("");
  const recognitionRef = useRef<any>(null);

  useEffect(() => {
    return () => {
      recognitionRef.current?.abort();
    };
  }, []);

  function toggleVoice() {
    if (listening) {
      recognitionRef.current?.stop();
      return;
    }

    const SpeechRecognition =
      (window as any).SpeechRecognition ||
      (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setVoiceError(
        "Voice input is unavailable in this browser. Try Chrome or Edge."
      );
      return;
    }

    setVoiceError("");

    const recognition = new SpeechRecognition();
    recognitionRef.current = recognition;

    recognition.lang = voiceLang;
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onstart = () => setListening(true);

    recognition.onresult = (event: any) => {
      const transcript = event.results[0][0].transcript;
      setInput(previous =>
        previous ? previous + " " + transcript : transcript
      );
    };

    recognition.onerror = () => {
      setListening(false);
      setVoiceError(
        "Voice input failed. Check microphone permissions and try again."
      );
    };

    recognition.onend = () => {
      setListening(false);
      recognitionRef.current = null;
    };

    try {
      recognition.start();
    } catch {
      setListening(false);
      setVoiceError("Unable to start voice input.");
    }
  }
  const [notice, setNotice] = useState("");

  const [busy, setBusy] = useState(false);
  const [thinking, setThinking] = useState(false);

  const [mobileMenu, setMobileMenu] =
    useState(false);

  const [messages, setMessages] =
    useState<Message[]>([]);

  const [preview, setPreview] =
    useState<Preview | null>(null);

  const [order, setOrder] =
    useState<Order | null>(null);

  const messagesEndRef =
    useRef<HTMLDivElement | null>(null);

  const initialized = useRef(false);
  const requestLock = useRef(false);

  // ==================== ERROR HANDLING ====================

  function showError(error: unknown) {

    const e = error as {
      response?: {
        data?: {
          detail?: unknown;
        };
      };
    };

    const detail = e.response?.data?.detail;

    const message =
      typeof detail === "string"
        ? detail
        : detail
          ? JSON.stringify(detail)
          : "Unable to connect to the backend.";

    setNotice(message);

    return message;
  }

  // ==================== CART ====================

  async function refreshCart() {

    const response = await api.get("/api/cart");

    setCart(response.data.items);
    setTotal(response.data.total);
  }

  // ==================== RESTAURANTS ====================

  async function loadRestaurants(
    currentCity: string,
    cuisine = ""
  ) {

    try {

      const response = await api.get(
        "/api/restaurants",
        {
          params: {
            city: currentCity,
            cuisine,
            open_only: true
          }
        }
      );

      setRestaurants(response.data.restaurants);

    } catch (error) {
      showError(error);
    }
  }

  // ==================== INITIALIZATION ====================

  async function initialize() {

    try {

      if (!sessionStorage.getItem("twiggy_token")) {

        const response = await api.post(
          "/api/eval/token",
          {
            diet: "veg",
            allergens: [],
            city: "Hyderabad",
            budget: 500
          }
        );

        sessionStorage.setItem(
          "twiggy_token",
          response.data.token
        );
      }

      const response = await api.get("/api/profile");

      const profile = response.data;

      setCity(profile.city);
      setDiet(profile.diet);
      setBudget(profile.budget);

      setAllergens(
        (profile.allergens || []).join(", ")
      );

      setAddress(profile.address || "");

      setLat(
        profile.lat == null
          ? ""
          : String(profile.lat)
      );

      setLng(
        profile.lng == null
          ? ""
          : String(profile.lng)
      );

      await refreshCart();

      await loadRestaurants(profile.city);

      setReady(true);

    } catch (error) {

      sessionStorage.removeItem("twiggy_token");

      setReady(false);

      showError(error);
    }
  }

  useEffect(() => {

    if (initialized.current) return;

    initialized.current = true;

    void initialize();

  }, []);

  // Automatically scroll to latest message

  useEffect(() => {

    if (page === "chat" && messages.length) {

      messagesEndRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "end"
      });
    }

  }, [messages, thinking, page]);

  // ==================== PROFILE ====================

  async function saveProfile() {

    if (requestLock.current || !ready) return;

    requestLock.current = true;
    setBusy(true);

    try {

      await api.put("/api/profile", {

        city,
        diet,
        budget,

        allergens: allergens
          .split(",")
          .map(a => a.trim())
          .filter(Boolean),

        address,

        lat: lat.trim()
          ? Number(lat)
          : null,

        lng: lng.trim()
          ? Number(lng)
          : null
      });

      setSelected(null);
      setDishes([]);
      setPreview(null);

      // Prevent outdated profile recommendations
      // from carrying into the new conversation.

      setMessages([]);

      await refreshCart();
      await loadRestaurants(city);

      setNotice("Preferences saved successfully.");

    } catch (error) {

      showError(error);

    } finally {

      requestLock.current = false;
      setBusy(false);
    }
  }

  // ==================== MENU ====================

  async function openMenu(
    restaurant: Restaurant
  ) {

    try {

      const response = await api.get(
        `/api/restaurants/${restaurant.id}/menu`
      );

      setSelected(restaurant);
      setDishes(response.data.menu);

    } catch (error) {

      showError(error);
    }
  }

  // ==================== UPDATE CART ====================

  async function changeQuantity(
    dishId: string,
    quantity: number
  ) {

    if (requestLock.current || !ready) return;

    requestLock.current = true;
    setBusy(true);

    try {

      await api.post("/api/cart/add", {

        dish_id: dishId,
        quantity
      });

      setPreview(null);

      await refreshCart();

      setNotice("Cart updated.");

    } catch (error) {

      showError(error);

    } finally {

      requestLock.current = false;
      setBusy(false);
    }
  }

  // ==================== ORDER PREVIEW ====================

  async function checkout() {

    if (requestLock.current || !ready) return;

    requestLock.current = true;
    setBusy(true);

    try {

      const response = await api.post(
        "/api/orders/preview"
      );

      setPreview(response.data);

    } catch (error) {

      showError(error);

    } finally {

      requestLock.current = false;
      setBusy(false);
    }
  }

  // ==================== CONFIRM ORDER ====================

  async function confirmOrder() {

    if (!preview || requestLock.current) return;

    let extra = false;

    if (preview.requires_extra_confirmation) {

      extra = window.confirm(
        "Your order exceeds ₹2,000. " +
        "Confirm this additional approval?"
      );

      if (!extra) return;
    }

    requestLock.current = true;
    setBusy(true);

    try {

      // Explicit user confirmation is sent
      // through the backend MCP client.

      const response = await api.post(
        "/api/chat/confirm",
        {
          confirmation_id: preview.confirmation_id,
          confirmed: true,
          extra_confirmation: extra
        },
        {
          timeout: 30000
        }
      );

      setOrder(response.data);
      setPreview(null);

      setMessages(previous => [

        ...previous,

        {
          role: "assistant",
          text:
            "Your demo order has been placed successfully! " +
            `Order ID: ${response.data.order_id}. ` +
            "You can follow its progress in My Orders."
        }
      ]);

      setPage("orders");

      setNotice(
        "Demo order placed successfully!"
      );

      await refreshCart();

    } catch (error) {

      showError(error);

    } finally {

      requestLock.current = false;
      setBusy(false);
    }
  }

  // ==================== ORDER TRACKING ====================

  useEffect(() => {

    if (!order?.order_id) return;

    if (
      order.status === "DELIVERED" ||
      order.status === "CANCELLED"
    ) return;

    const orderId = order.order_id;

    let active = true;

    const timer = window.setInterval(async () => {

      try {

        const response = await api.get(
          `/api/orders/${orderId}`
        );

        if (!active) return;

        setOrder({
          order_id: orderId,
          status: response.data.status,
          eta_minutes: response.data.eta_minutes
        });

      } catch (error) {

        if (active) showError(error);
      }

    }, 5000);

    return () => {

      active = false;

      window.clearInterval(timer);
    };

  }, [order?.order_id, order?.status]);

  // ==================== CANCEL ORDER ====================

  async function cancelCurrentOrder() {

    if (!order || requestLock.current) return;

    if (!window.confirm("Cancel this demo order?")) {
      return;
    }

    requestLock.current = true;
    setBusy(true);

    try {

      await api.post(
        `/api/orders/${order.order_id}/cancel`
      );

      setOrder({
        ...order,
        status: "CANCELLED"
      });

      setNotice("Demo order cancelled.");

    } catch (error) {

      showError(error);

    } finally {

      requestLock.current = false;
      setBusy(false);
    }
  }

  // ==================== LIVE AI CHAT ====================

  async function sendMessage(text = input) {

    const message = text.trim();

    if (
      !message ||
      requestLock.current ||
      !ready
    ) return;

    if (message.length > 4000) {

      setNotice(
        "Please keep your message under 4,000 characters."
      );

      return;
    }

    requestLock.current = true;

    setBusy(true);
    setThinking(true);

    setNotice("");
    setInput("");
    setPage("chat");

    // Only conversation text is sent to Gemini.
    // Tool traces and metrics stay in the UI.

    const history = messages
      .slice(-30)
      .map(item => ({
        role: item.role,
        text: item.text.slice(0, 6000)
      }));

    setMessages(previous => [

      ...previous,

      {
        role: "user",
        text: message
      }
    ]);

    try {

      const response = await api.post<ChatResponse>(
        "/api/chat",
        {
          message,
          history
        },
        {
          timeout: 120000
        }
      );

      const data = response.data;

      setMessages(previous => [

        ...previous,

        {
          role: "assistant",
          text: data.reply,
          trace: data.tool_trace,
          metrics: data.metrics
        }
      ]);

      // Cart mutations invalidate older previews.

      if (
        data.tool_trace?.some(
          item =>
            item.tool === "add_to_cart" &&
            item.success
        )
      ) {

        setPreview(null);
      }

      // Preview does not place an order.
      // User must explicitly confirm in the modal.

      if (data.pending_confirmation) {

        setPreview(data.pending_confirmation);
      }

      await refreshCart();

    } catch (error) {

      showError(error);

      setMessages(previous => [

        ...previous,

        {
          role: "assistant",
          text:
            "I couldn't complete that request right now. " +
            "Please check your cart before retrying."
        }
      ]);

      // A tool may have updated the cart before
      // an AI request failed or timed out.

      try {

        await refreshCart();

      } catch {

        // Preserve the original error notice.
      }

    } finally {

      requestLock.current = false;

      setThinking(false);
      setBusy(false);
    }
  }

  // ==================== RESET CHAT ====================

  function resetChat() {

    if (requestLock.current) return;

    setMessages([]);
    setPreview(null);
    setInput("");
    setNotice("New conversation started.");
  }

  // ==================== UI ====================

  return (

    <div className="app-shell">

      {/* HEADER */}

      <header className="topbar">

        <button
          className="mobile-toggle"
          onClick={() =>
            setMobileMenu(!mobileMenu)
          }
          aria-label="Toggle navigation"
        >
          <Menu />
        </button>

        <div className="brand">

          <div className="brand-icon">
            <Utensils />
          </div>

          <span>
            twiggy
            <span className="orange">genie</span>
          </span>

        </div>

        <div className="header-right">

          <span className="location">
            <MapPin size={17} /> {city}
          </span>

          <span className="connection">

            <span
              className={
                ready ? "online" : "offline"
              }
            />

            {
              ready
                ? "Backend connected"
                : "Connecting"
            }

          </span>

          <button
            className="icon-button"
            onClick={() => setPage("profile")}
            aria-label="Profile"
          >
            <UserCircle />
          </button>

        </div>

      </header>

      <div className="dashboard">

        {/* SIDEBAR */}

        <aside
          className={
            `sidebar ${mobileMenu ? "visible" : ""}`
          }
        >

          <p className="section-label">
            WORKSPACE
          </p>

          {navigation.map(item => (

            <button
              key={item.id}
              className={
                `nav-item ${
                  page === item.id ? "active" : ""
                }`
              }
              onClick={() => {

                setPage(item.id);
                setMobileMenu(false);
              }}
            >

              <item.icon size={20} />

              {item.label}

            </button>

          ))}

          <div className="safety-card">

            <ShieldCheck size={26} />

            <h4>Safety first</h4>

            <p>
              Diet and allergen checks are
              enforced by the backend.
            </p>

          </div>

          <div className="sidebar-footer">

            <Zap size={16} />

            Gemini AI + MCP

          </div>

        </aside>

        {/* MAIN CONTENT */}

        <main className="main-content">

          {notice && (

            <div className="notice" role="status">

              <span>{notice}</span>

              <button
                onClick={() => setNotice("")}
                aria-label="Dismiss"
              >
                <X size={18} />
              </button>

            </div>

          )}

          {/* CHAT PAGE */}

          {page === "chat" && (

            <motion.section
              className="chat-page"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
            >

              {messages.length === 0 ? (

                <>

                  <div className="hero">

                    <div className="genie-orb">
                      <Sparkles size={42} />
                    </div>

                    <span className="eyebrow">
                      YOUR PERSONAL FOOD COMPANION
                    </span>

                    <h1>

                      Good food.<br />

                      <span className="orange">
                        Zero confusion.
                      </span>

                    </h1>

                    <p>
                      Discover meals that match your
                      taste, dietary preferences
                      and budget.
                    </p>

                  </div>

                  <div className="suggestion-grid">

                    {suggestions.map(item => (

                      <button
                        className="suggestion"
                        key={item.title}
                        disabled={busy || !ready}
                        onClick={() =>
                          void sendMessage(item.text)
                        }
                      >

                        <span className="food-emoji">
                          {item.emoji}
                        </span>

                        <strong>{item.title}</strong>

                        <ArrowRight size={16} />

                      </button>

                    ))}

                  </div>

                </>

              ) : (

                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 12,
                    marginBottom: 20
                  }}
                >

                  <div>

                    <span className="eyebrow">
                      YOUR AI FOOD ASSISTANT
                    </span>

                    <h2>Genie Chat</h2>

                  </div>

                  <button
                    className="secondary-button"
                    disabled={busy}
                    onClick={resetChat}
                  >
                    <Plus size={16} />
                    New Chat
                  </button>

                </div>

              )}

              {/* CHAT MESSAGES */}

              <div
                className="messages"
                aria-live="polite"
              >

                {messages.map((message, index) => (

                  <motion.div
                    key={index}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    className={`message ${message.role}`}
                  >

                    {message.role === "assistant" && (

                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: 8,
                          marginBottom: 12,
                          color: "#f97316",
                          fontWeight: 700
                        }}
                      >

                        <Bot size={20} />

                        Twiggy Genie

                      </div>

                    )}

                    {formatMessage(message.text)}

                    {/* MCP TOOL TRACE */}

                    {!!message.trace?.length && (

                      <details
                        style={{
                          marginTop: 15,
                          padding: 12,
                          borderRadius: 12,
                          background: "#fff7ed",
                          border: "1px solid #fed7aa",
                          color: "#9a3412"
                        }}
                      >

                        <summary
                          style={{
                            cursor: "pointer",
                            fontSize: 13,
                            fontWeight: 700
                          }}
                        >

                          MCP Activity ·{" "}
                          {message.trace.length} tool
                          {message.trace.length !== 1
                            ? "s"
                            : ""}

                        </summary>

                        {message.trace.map((tool, i) => (

                          <div
                            key={i}
                            style={{
                              display: "flex",
                              alignItems: "center",
                              gap: 8,
                              marginTop: 12,
                              fontSize: 12
                            }}
                          >

                            {tool.success ? (

                              <CheckCircle2
                                size={17}
                                color="#16a34a"
                              />

                            ) : (

                              <AlertCircle
                                size={17}
                                color="#dc2626"
                              />

                            )}

                            <div style={{ flex: 1 }}>

                              <strong>

                                {toolLabels[tool.tool] ||
                                  tool.tool}

                              </strong>

                              <div>
                                {tool.tool}
                              </div>

                            </div>

                            <span>

                              {
                                tool.duration_ms.toFixed(0)
                              } ms

                            </span>

                          </div>

                        ))}

                      </details>

                    )}

                    {/* RESPONSE METRICS */}

                    {message.metrics && (

                      <div
                        style={{
                          display: "flex",
                          flexWrap: "wrap",
                          alignItems: "center",
                          gap: 12,
                          marginTop: 12,
                          fontSize: 11,
                          opacity: 0.8
                        }}
                      >

                        <span>

                          <Clock
                            size={12}
                            style={{
                              verticalAlign: "middle"
                            }}
                          />

                          {" "}

                          {
                            (
                              message.metrics.latency_ms /
                              1000
                            ).toFixed(2)
                          }s

                        </span>

                        <span>

                          <Activity
                            size={12}
                            style={{
                              verticalAlign: "middle"
                            }}
                          />

                          {" "}

                          {message.metrics.tool_calls}
                          {" tools"}

                        </span>

                        <span>
                          {message.metrics.model}
                        </span>

                        <span>

                          {
                            message.metrics.input_tokens +
                            message.metrics.output_tokens
                          } tokens

                        </span>

                      </div>

                    )}

                  </motion.div>

                ))}

                {/* AI LOADING ANIMATION */}

                {thinking && (

                  <motion.div
                    className="message assistant"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                  >

                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 12
                      }}
                    >

                      <motion.div
                        animate={{ rotate: 360 }}
                        transition={{
                          repeat: Infinity,
                          duration: 1.5,
                          ease: "linear"
                        }}
                      >

                        <LoaderCircle
                          size={24}
                          color="#f97316"
                        />

                      </motion.div>

                      <div>

                        <strong>
                          Genie is thinking...
                        </strong>

                        <p
                          style={{
                            fontSize: 12,
                            marginTop: 5,
                            opacity: 0.7
                          }}
                        >

                          Checking your preferences
                          and available food options.

                        </p>

                      </div>

                    </div>

                  </motion.div>

                )}

                <div ref={messagesEndRef} />

              </div>

              {/* CHAT INPUT */}

              <form
                className="chat-input"
                onSubmit={event => {

                  event.preventDefault();

                  void sendMessage();
                }}
              >

                <Sparkles size={21} />

                <input
                  value={input}
                  maxLength={4000}
                  disabled={!ready || thinking}
                  onChange={e =>
                    setInput(e.target.value)
                  }
                  placeholder={
                    thinking
                      ? "Genie is preparing your response..."
                      : "What are you craving today?"
                  }
                />

                <select
                  className="voice-language"
                  value={voiceLang}
                  disabled={listening}
                  aria-label="Voice input language"
                  onChange={e => setVoiceLang(e.target.value)}
                >
                  <option value="en-IN">EN</option>
                  <option value="te-IN">TE</option>
                  <option value="hi-IN">HI</option>
                </select>

                <button
                  type="button"
                  className={`voice-mic ${listening ? "listening" : ""}`}
                  onClick={toggleVoice}
                  disabled={thinking}
                  aria-label={listening ? "Stop recording" : "Start voice input"}
                  title={listening ? "Stop recording" : "Speak your order"}
                >
                  {listening ? <MicOff size={20} /> : <Mic size={20} />}
                </button>

                {voiceError && (
                  <span className="voice-error" role="alert">
                    {voiceError}
                  </span>
                )}

                <button
                  type="submit"
                  disabled={
                    busy ||
                    !ready ||
                    !input.trim()
                  }
                  aria-label="Send message"
                >

                  {thinking ? (

                    <LoaderCircle size={20} />

                  ) : (

                    <Send size={20} />

                  )}

                </button>

              </form>

              <p className="small-note">

                Powered by Gemini AI + MCP ·
                Simulated food ordering

              </p>

            </motion.section>

          )}

          {/* EXPLORE PAGE */}

          {page === "explore" && (

            <section>

              <div className="page-heading">

                <span className="eyebrow">
                  DISCOVER YOUR NEXT MEAL
                </span>

                <h1>

                  {
                    selected
                      ? selected.name
                      : "Explore Food"
                  }

                </h1>

                <p>
                  Fresh choices from restaurants
                  in {city}.
                </p>

              </div>

              {selected ? (

                <>

                  <button
                    className="secondary-button"
                    onClick={() => setSelected(null)}
                  >
                    ← All restaurants
                  </button>

                  <div className="food-grid">

                    {dishes.map(dish => (

                      <article
                        className="food-card"
                        key={dish.id}
                      >

                        <div className="food-visual">
                          🍽️
                        </div>

                        <span className="diet-label">
                          {dish.veg_type}
                        </span>

                        <h3>{dish.name}</h3>

                        <p>

                          ★ {dish.rating} ·{" "}
                          {dish.prep_minutes} min

                        </p>

                        <div className="card-bottom">

                          <strong>₹{dish.price}</strong>

                          <button
                            disabled={busy || !ready}
                            className="add-button"
                            onClick={() =>

                              void changeQuantity(

                                dish.id,

                                (
                                  cart.find(
                                    item =>
                                      item.dish_id === dish.id
                                  )?.quantity || 0
                                ) + 1
                              )
                            }
                          >

                            <Plus size={16} />

                            Add

                          </button>

                        </div>

                      </article>

                    ))}

                  </div>

                </>

              ) : (

                <div className="food-grid">

                  {restaurants.map(restaurant => (

                    <button
                      className="restaurant-card"
                      key={restaurant.id}
                      onClick={() =>
                        void openMenu(restaurant)
                      }
                    >

                      <div className="food-visual">
                        🍴
                      </div>

                      <h3>{restaurant.name}</h3>

                      <p>
                        {String(restaurant.cuisine)}
                      </p>

                      <span className="rating">

                        <Star size={14} />

                        {restaurant.rating}

                      </span>

                      <span className="menu-link">

                        View menu

                        <ArrowRight size={15} />

                      </span>

                    </button>

                  ))}

                </div>

              )}

            </section>

          )}

          {/* PROFILE PAGE */}

          {page === "profile" && (

            <section className="profile-page">

              <div className="page-heading">

                <span className="eyebrow">
                  MADE FOR YOU
                </span>

                <h1>Your Preferences</h1>

                <p>
                  Personalize your food ordering
                  experience.
                </p>

              </div>

              <form
                className="profile-form"
                onSubmit={e => {

                  e.preventDefault();

                  void saveProfile();
                }}
              >

                <label>

                  City

                  <select
                    value={city}
                    disabled={busy}
                    onChange={e =>
                      setCity(e.target.value)
                    }
                  >

                    {cities.map(c => (

                      <option key={c}>{c}</option>

                    ))}

                  </select>

                </label>

                <label>

                  Dietary preference

                  <select
                    value={diet}
                    disabled={busy}
                    onChange={e =>
                      setDiet(e.target.value)
                    }
                  >

                    <option value="veg">
                      Vegetarian
                    </option>

                    <option value="jain">
                      Jain
                    </option>

                    <option value="eggetarian">
                      Eggetarian
                    </option>

                    <option value="nonveg">
                      Non-vegetarian
                    </option>

                  </select>

                </label>

                <label>

                  Food budget (₹)

                  <input
                    type="number"
                    min="1"
                    max="100000"
                    required
                    value={budget}
                    disabled={busy}
                    onChange={e =>
                      setBudget(Number(e.target.value))
                    }
                  />

                </label>

                <label>

                  Allergens (comma separated)

                  <input
                    value={allergens}
                    disabled={busy}
                    onChange={e =>
                      setAllergens(e.target.value)
                    }
                    placeholder="peanut, gluten, tree_nut"
                  />

                </label>

                <label>

                  Demo delivery address

                  <input
                    value={address}
                    disabled={busy}
                    onChange={e =>
                      setAddress(e.target.value)
                    }
                    placeholder="Use a fictional demo address"
                  />

                </label>

                <label>

                  Latitude

                  <input
                    type="number"
                    step="any"
                    min="-90"
                    max="90"
                    value={lat}
                    disabled={busy}
                    onChange={e =>
                      setLat(e.target.value)
                    }
                  />

                </label>

                <label>

                  Longitude

                  <input
                    type="number"
                    step="any"
                    min="-180"
                    max="180"
                    value={lng}
                    disabled={busy}
                    onChange={e =>
                      setLng(e.target.value)
                    }
                  />

                </label>

                <button
                  className="primary-button"
                  disabled={!ready || busy}
                >

                  Save Preferences

                </button>

              </form>

            </section>

          )}

          {/* ORDERS PAGE */}

          {page === "orders" && (

            <section>

              <div className="page-heading">

                <span className="eyebrow">
                  DELIVERY JOURNEY
                </span>

                <h1>Track Your Order</h1>

              </div>

              {order ? (

                <div className="tracking-card">

                  <Package size={45} />

                  <h2>

                    {order.status.replaceAll("_", " ")}

                  </h2>

                  <p>

                    Estimated delivery:{" "}
                    {order.eta_minutes ?? "—"} min

                  </p>

                  <p className="small-note">

                    Simulated delivery

                  </p>

                  <p
                    style={{
                      fontSize: 12,
                      overflowWrap: "anywhere"
                    }}
                  >

                    Order ID: {order.order_id}

                  </p>

                  {order.status !== "CANCELLED" && (

                    <div className="tracking-steps">

                      {stages.map((stage, index) => (

                        <div
                          key={stage}
                          className={
                            index <= stages.indexOf(
                              order.status
                            )
                              ? "step complete"
                              : "step"
                          }
                        >

                          <span>{index + 1}</span>

                          {stage.replaceAll("_", " ")}

                        </div>

                      ))}

                    </div>

                  )}

                  {
                    ["PLACED", "ACCEPTED"].includes(
                      order.status
                    ) && (

                      <button
                        className="secondary-button"
                        disabled={busy}
                        onClick={() =>
                          void cancelCurrentOrder()
                        }
                      >

                        Cancel order

                      </button>

                    )
                  }

                </div>

              ) : (

                <div className="empty-state">

                  <Package size={50} />

                  <h3>No active order</h3>

                  <button
                    className="primary-button"
                    onClick={() =>
                      setPage("explore")
                    }
                  >

                    Explore Food

                  </button>

                </div>

              )}

            </section>

          )}

        </main>

        {/* CART PANEL */}

        <aside className="cart-panel">

          <div className="cart-heading">

            <ShoppingBag size={23} />

            <h2>Your Cart</h2>

            <span className="cart-count">

              {
                cart.reduce(
                  (sum, item) => sum + item.quantity,
                  0
                )
              }

            </span>

          </div>

          {cart.length === 0 ? (

            <div className="empty-state">

              <ShoppingBag size={50} />

              <h3>Your cart is empty</h3>

              <p>
                Something delicious is waiting!
              </p>

            </div>

          ) : (

            <div className="cart-items">

              {cart.map(item => (

                <div
                  className="cart-item"
                  key={item.dish_id}
                >

                  <strong>{item.name}</strong>

                  <p>₹{item.subtotal}</p>

                  <div className="quantity">

                    <button
                      disabled={busy}
                      onClick={() =>
                        void changeQuantity(
                          item.dish_id,
                          item.quantity - 1
                        )
                      }
                      aria-label="Decrease quantity"
                    >

                      <Minus size={15} />

                    </button>

                    <span>{item.quantity}</span>

                    <button
                      disabled={busy}
                      onClick={() =>
                        void changeQuantity(
                          item.dish_id,
                          item.quantity + 1
                        )
                      }
                      aria-label="Increase quantity"
                    >

                      <Plus size={15} />

                    </button>

                    <button
                      disabled={busy}
                      onClick={() =>
                        void changeQuantity(
                          item.dish_id,
                          0
                        )
                      }
                      aria-label="Remove item"
                    >

                      <Trash2 size={15} />

                    </button>

                  </div>

                </div>

              ))}

            </div>

          )}

          <div className="cart-summary">

            <p>
              Budget <strong>₹{budget}</strong>
            </p>

            <p>
              Total <strong>₹{total}</strong>
            </p>

            <button
              className="primary-button"
              disabled={
                !cart.length ||
                busy ||
                !ready
              }
              onClick={() => void checkout()}
            >

              Review Order

              <ArrowRight size={18} />

            </button>

          </div>

          <div className="secure-note">

            <ShieldCheck size={17} />

            Protected checkout

          </div>

        </aside>

      </div>

      {/* EXPLICIT CONFIRMATION MODAL */}

      {preview && (

        <div className="modal-overlay">

          <motion.div
            className="modal"
            initial={{ scale: 0.95 }}
            animate={{ scale: 1 }}
            role="dialog"
            aria-modal="true"
            aria-label="Review order"
          >

            <Sparkles size={35} />

            <h2>Ready to order?</h2>

            <p>
              Review your simulated order
              before confirming.
            </p>

            {(preview.items || cart).map(item => (

              <p key={item.dish_id}>

                {item.quantity} × {item.name}
                {" — "}₹{item.subtotal}

              </p>

            ))}

            <h3>Total: ₹{preview.total}</h3>

            <p>

              ETA:{" "}

              {
                preview.eta_minutes == null
                  ? "Address required"
                  : `${preview.eta_minutes} min`
              }

            </p>

            {preview.requires_extra_confirmation && (

              <p
                style={{
                  color: "#b45309",
                  fontWeight: 600
                }}
              >

                Additional approval required:
                order exceeds ₹2,000.

              </p>

            )}

            <p className="small-note">

              Confirmation expires 5 minutes
              after preview creation.

            </p>

            <button
              className="primary-button"
              disabled={busy}
              onClick={() => void confirmOrder()}
            >

              {
                busy
                  ? "Processing..."
                  : "Confirm Demo Order"
              }

            </button>

            <button
              className="secondary-button"
              disabled={busy}
              onClick={() => setPreview(null)}
            >

              Go back

            </button>

          </motion.div>

        </div>

      )}

    </div>
  );
}

export default App;