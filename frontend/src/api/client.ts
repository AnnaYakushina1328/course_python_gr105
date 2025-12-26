import axios from "axios";

export const api = axios.create({
  baseURL: "/api",
  withCredentials: true
});

// Обработка ошибок
api.interceptors.response.use(
  (response) => response,
  (error) => {
    // Логируем ошибки для отладки
    if (error.response) {
      console.error("API Error:", error.response.status, error.response.data);
    } else if (error.request) {
      console.error("Network Error:", error.request);
    } else {
      console.error("Error:", error.message);
    }
    return Promise.reject(error);
  }
);

export interface Plan {
  id: number;
  name: string;
  description: string;
  price: "";
  billing_cycle_value: string,
  billing_cycle_unit: string,
  is_active: boolean;
}

export interface Subscription {
  id: number;
  plan: Plan;
  status: string;
  auto_renew: boolean;
}

export interface Notification {
  id: number;
  title: string;
  message: string;
  is_read: boolean;
}

export interface User {
  id: number;
  username: string;
  email: string;
  role: string;
  balance: "";
  date_joined: string;
  is_superuser?: boolean;
  is_admin?: boolean;
}

export const fetchPlans = async () => {
  const { data } = await api.get("/plans/");
  // DRF может возвращать массив напрямую или объект с results
  return Array.isArray(data) ? data : (data.results || []);
};

export const fetchSubscriptions = async () => {
  const { data } = await api.get("/subscriptions/");
  // DRF может возвращать массив напрямую или объект с results
  return Array.isArray(data) ? data : (data.results || []);
};

export const fetchNotifications = async () => {
  const { data } = await api.get("/notifications/");
  // DRF может возвращать массив напрямую или объект с results
  return Array.isArray(data) ? data : (data.results || []);
};

export const fetchCurrentUser = async () => {
  const { data } = await api.get<User>("/users/me/");
  return data;
};

export const logout = async () => {
  // Django logout через API
  try {
    await api.post("/users/logout/");
  } catch (error) {
    // Игнорируем ошибки при выходе
    console.log("Logout completed");
  }
};

export const createSubscription = async (planId: number, promotionCode?: string) => {
  const { data } = await api.post("/subscriptions/create_subscription/", {
    plan_id: planId,
    ...(promotionCode && { promotion_code: promotionCode })
  });
  return data;
};

export const cancelSubscription = async (subscriptionId: number) => {
  const { data } = await api.post(`/subscriptions/${subscriptionId}/cancel/`);
  return data;
};

export const toggleAutoRenew = async (subscriptionId: number) => {
  const { data } = await api.post(`/subscriptions/${subscriptionId}/toggle_auto_renew/`);
  return data;
};

export const depositBalance = async (amount: string) => {
  const { data } = await api.post("/users/deposit/", { amount });
  return data;
};

export const validatePromoCode = async (code: string) => {
  const { data } = await api.get(`/promotions/validate/${code}/`);
  return data;
};


