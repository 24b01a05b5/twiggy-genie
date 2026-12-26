
import axios from "axios";

const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_URL ||
    "http://127.0.0.1:8000",
  timeout: 15000,
});

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem("twiggy_token");

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

export const signup = (data: object) =>
  api.post("/api/auth/signup", data);

export const login = (data: object) =>
  api.post("/api/auth/login", data);

export const getProfile = () =>
  api.get("/api/profile");

export const updateProfile = (data: object) =>
  api.put("/api/profile", data);

export const getStats = () =>
  api.get("/api/stats");

export const searchRestaurants = (
  city: string,
  cuisine = ""
) =>
  api.get("/api/restaurants", {
    params: {
      city,
      cuisine,
      open_only: true,
    },
  });

export const getMenu = (restaurantId: string) =>
  api.get(`/api/restaurants/${restaurantId}/menu`);

export const addToCart = (
  dishId: string,
  quantity = 1
) =>
  api.post("/api/cart/add", {
    dish_id: dishId,
    quantity,
  });

export const viewCart = () =>
  api.get("/api/cart");

export const clearCart = () =>
  api.delete("/api/cart");

export const previewOrder = () =>
  api.post("/api/orders/preview");

export const placeOrder = (
  confirmationId: string,
  confirmed: boolean,
  extraConfirmation = false
) =>
  api.post("/api/orders/place", {
    confirmation_id: confirmationId,
    confirmed,
    extra_confirmation: extraConfirmation,
  });

export const trackOrder = (orderId: string) =>
  api.get(`/api/orders/${orderId}`);

export const cancelOrder = (orderId: string) =>
  api.post(`/api/orders/${orderId}/cancel`);

export default api;
