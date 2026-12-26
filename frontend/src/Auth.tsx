
import { useState, type ReactNode, type FormEvent } from "react";
import {
  Utensils, Sparkles, ShieldCheck,
  ArrowRight, LogOut
} from "lucide-react";
import api from "./api";
import "./Auth.css";

export default function Auth({ children }: { children: ReactNode }) {
  const [authenticated, setAuthenticated] = useState(
    Boolean(sessionStorage.getItem("twiggy_token"))
  );

  const [mode, setMode] = useState<"login" | "signup">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [city, setCity] = useState("Hyderabad");
  const [diet, setDiet] = useState("veg");
  const [allergens, setAllergens] = useState("");
  const [budget, setBudget] = useState(500);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const locations: Record<string, number[]> = {
    Hyderabad: [17.3850, 78.4867],
    Bengaluru: [12.9716, 77.5946],
    Mumbai: [19.0760, 72.8777],
    Delhi: [28.6139, 77.2090],
    Chennai: [13.0827, 80.2707],
    Pune: [18.5204, 73.8567]
  };

  function finish(token: string) {
    if (!token) throw new Error("Missing authentication token");

    sessionStorage.setItem("twiggy_token", token);
    setPassword("");
    setAuthenticated(true);
  }

  function handleError(err: unknown) {
    const e = err as {
      response?: { data?: { detail?: unknown } };
    };

    const detail = e.response?.data?.detail;

    setError(
      typeof detail === "string"
        ? detail
        : detail
          ? JSON.stringify(detail)
          : "Unable to connect. Please try again."
    );
  }

  async function submit(event: FormEvent) {
    event.preventDefault();

    if (busy) return;

    setBusy(true);
    setError("");

    try {
      if (mode === "signup") {
        const [lat, lng] = locations[city];

        await api.post("/api/signup", {
          name,
          email,
          password,
          city,
          diet,
          budget,
          allergens: allergens
            .split(",")
            .map(a => a.trim())
            .filter(Boolean),
          address: `Demo Campus, ${city}`,
          lat,
          lng
        });
      }

      const response = await api.post("/api/login", {
        email,
        password
      });

      finish(response.data.token);

    } catch (err) {
      handleError(err);
    } finally {
      setBusy(false);
    }
  }

  async function tryDemo() {
    if (busy) return;

    setBusy(true);
    setError("");

    try {
      const response = await api.post("/api/eval/token", {
        city: "Hyderabad",
        diet: "veg",
        allergens: [],
        budget: 500
      });

      const token = response.data.token;

      sessionStorage.setItem("twiggy_token", token);

      await api.put("/api/profile", {
        city: "Hyderabad",
        diet: "veg",
        allergens: [],
        budget: 500,
        address: "Demo Campus, Hyderabad",
        lat: 17.3850,
        lng: 78.4867
      });

      finish(token);

    } catch (err) {
      sessionStorage.removeItem("twiggy_token");
      handleError(err);
    } finally {
      setBusy(false);
    }
  }

  function logout() {
    sessionStorage.removeItem("twiggy_token");
    setAuthenticated(false);
    setPassword("");
    setError("");
  }

  if (authenticated) {
    return (
      <>
        {children}

        <button
          className="auth-logout"
          onClick={logout}
          title="Logout"
        >
          <LogOut size={17} />
          Logout
        </button>
      </>
    );
  }

  return (
    <div className="auth-shell">
      <section className="auth-banner">
        <div className="auth-brand">
          <Utensils size={30} />
          twiggygenie
        </div>

        <div className="auth-intro">
          <div className="auth-sparkle">
            <Sparkles size={42} />
          </div>

          <span>YOUR INTELLIGENT FOOD COMPANION</span>

          <h1>
            Your cravings.
            <br />
            Your rules.
            <br />
            Your Genie.
          </h1>

          <p>
            Discover personalized meals, manage your cart
            and order through natural conversations.
          </p>

          <div className="auth-features">
            <div>✓ Intelligent food discovery</div>
            <div>✓ Dietary and allergen protection</div>
            <div>✓ Secure MCP-powered ordering</div>
            <div>✓ Personalized budget controls</div>
          </div>
        </div>

        <small>Powered by Gemini AI + MCP</small>
      </section>

      <section className="auth-main">
        <div className="auth-card">
          <div className="auth-tabs">
            <button
              type="button"
              className={mode === "login" ? "active" : ""}
              onClick={() => {
                setMode("login");
                setError("");
              }}
            >
              Sign In
            </button>

            <button
              type="button"
              className={mode === "signup" ? "active" : ""}
              onClick={() => {
                setMode("signup");
                setError("");
              }}
            >
              Create Account
            </button>
          </div>

          <h2>
            {mode === "login"
              ? "Welcome back!"
              : "Meet your food Genie"}
          </h2>

          <p className="auth-subtitle">
            {mode === "login"
              ? "Sign in to continue your food journey."
              : "Create your personalized food experience."}
          </p>

          {error && (
            <div className="auth-error">{error}</div>
          )}

          <form onSubmit={submit}>
            {mode === "signup" && (
              <label>
                Full name
                <input
                  required
                  value={name}
                  onChange={e => setName(e.target.value)}
                  placeholder="Enter your name"
                />
              </label>
            )}

            <label>
              Email address
              <input
                type="email"
                required
                value={email}
                onChange={e => setEmail(e.target.value)}
                placeholder="you@example.com"
                autoComplete="email"
              />
            </label>

            <label>
              Password
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={e => setPassword(e.target.value)}
                placeholder="At least 8 characters"
                autoComplete={
                  mode === "signup"
                    ? "new-password"
                    : "current-password"
                }
              />
            </label>

            {mode === "signup" && (
              <>
                <div className="auth-grid">
                  <label>
                    City
                    <select
                      value={city}
                      onChange={e => setCity(e.target.value)}
                    >
                      {Object.keys(locations).map(c => (
                        <option key={c}>{c}</option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Dietary preference
                    <select
                      value={diet}
                      onChange={e => setDiet(e.target.value)}
                    >
                      <option value="veg">Vegetarian</option>
                      <option value="jain">Jain</option>
                      <option value="eggetarian">Eggetarian</option>
                      <option value="nonveg">Non-vegetarian</option>
                    </select>
                  </label>
                </div>

                <label>
                  Allergens
                  <input
                    value={allergens}
                    onChange={e => setAllergens(e.target.value)}
                    placeholder="peanut, gluten, tree_nut"
                  />
                </label>

                <label>
                  Default budget (₹)
                  <input
                    type="number"
                    required
                    min={1}
                    max={100000}
                    value={budget}
                    onChange={e => setBudget(Number(e.target.value))}
                  />
                </label>

                <small>
                  A sample delivery location is assigned for
                  simulated ordering. Edit it in My Profile.
                </small>
              </>
            )}

            <button
              type="submit"
              className="auth-primary"
              disabled={busy}
            >
              {busy
                ? "Please wait..."
                : mode === "login"
                  ? "Sign In"
                  : "Create Account"}
              <ArrowRight size={18} />
            </button>
          </form>

          <div className="auth-divider">
            <span>or explore without an account</span>
          </div>

          <button
            className="auth-demo"
            disabled={busy}
            onClick={tryDemo}
          >
            <Sparkles size={19} />
            Try Live Demo
          </button>

          <div className="auth-security">
            <ShieldCheck size={17} />
            Protected accounts · Simulated orders
          </div>
        </div>
      </section>
    </div>
  );
}
