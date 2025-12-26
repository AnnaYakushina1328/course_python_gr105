import { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Card, CardTitle, CardSubtitle, Button, Input, Label } from "../components/ui";
import { api, Plan, User } from "../api/client";
import { useNavigate } from "react-router-dom";

interface Promotion {
  id: number;
  code: string;
  name: string;
  description: string;
  discount_percent: string;
  discount_fixed: string;
  valid_from: string;
  valid_until: string;
  max_uses: number;
  is_active: boolean;
}

export function AdminPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<"plans" | "promotions" | "users">("plans");
  const [editingUser, setEditingUser] = useState<User | null>(null);
  const [showCreateUser, setShowCreateUser] = useState(false);

  // Форма для создания пользователя
  const [userForm, setUserForm] = useState({
    username: "",
    email: "",
    password: "",
    password_confirm: "",
    role: "user",
    balance: "0.00"
  });

  // Форма для плана
  const [planForm, setPlanForm] = useState({
    name: "",
    description: "",
    price: "",
    billing_cycle_value: "30",
    billing_cycle_unit: "days",
    is_active: true,
    features: "{}"
  });

  // Форма для промо-кода
  const [promoForm, setPromoForm] = useState({
    code: "",
    name: "",
    description: "",
    discount_percent: "",
    discount_fixed: "",
    valid_from: "",
    valid_until: "",
    max_uses: "1000",
    is_active: true
  });

  // 1. Запрос для планов
  const { 
    data: plans, 
    error: plansError 
  } = useQuery<Plan[]>({
    queryKey: ["adminPlans"],
    queryFn: async () => {
      const { data } = await api.get("/admin/plans/");
      return Array.isArray(data) ? data : (data.results || []);
    }
  });

  // 2. Запрос для промо-кодов
  const { 
    data: promotions, 
    error: promotionsError 
  } = useQuery<Promotion[]>({
    queryKey: ["adminPromotions"],
    queryFn: async () => {
      const { data } = await api.get("/admin/promotions/");
      return Array.isArray(data) ? data : (data.results || []);
    }
  });

  // 3. Запрос для пользователей
  const { 
    data: users, 
    error: usersError 
  } = useQuery<User[]>({
    queryKey: ["adminUsers"],
    queryFn: async () => {
      const { data } = await api.get("/users/");
      return Array.isArray(data) ? data : (data.results || []);
    }
  });

  // Обработка ошибок в useEffect
  useEffect(() => {
    const handleError = (error: any) => {
      if (error?.response?.status === 403 || error?.response?.status === 401) {
        navigate("/");
      }
    };

    if (plansError) handleError(plansError);
    if (promotionsError) handleError(promotionsError);
    if (usersError) handleError(usersError);
  }, [plansError, promotionsError, usersError, navigate]);

  const createPlanMutation = useMutation({
    mutationFn: async (data: any) => {
      const features = planForm.features ? JSON.parse(planForm.features) : {};
      const response = await api.post("/admin/plans/", {
        ...data,
        features,
        is_active: data.is_active === true || data.is_active === "true"
      });
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["adminPlans"] });
      queryClient.invalidateQueries({ queryKey: ["plans"] });
      setPlanForm({
        name: "",
        description: "",
        price: "",
        billing_cycle_value: "30",
        billing_cycle_unit: "days",
        is_active: true,
        features: "{}"
      });
      alert("Тарифный план создан!");
    },
    onError: (error: any) => {
      alert(`Ошибка: ${error?.response?.data?.error || error.message}`);
    }
  });

  const createPromoMutation = useMutation({
    mutationFn: async (data: any) => {
      const response = await api.post("/admin/promotions/", {
        ...data,
        discount_percent: data.discount_percent || null,
        discount_fixed: data.discount_fixed || null,
        is_active: data.is_active === true || data.is_active === "true"
      });
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["adminPromotions"] });
      setPromoForm({
        code: "",
        name: "",
        description: "",
        discount_percent: "",
        discount_fixed: "",
        valid_from: "",
        valid_until: "",
        max_uses: "1000",
        is_active: true
      });
      alert("Промо-код создан!");
    },
    onError: (error: any) => {
      alert(`Ошибка: ${error?.response?.data?.error || error.message}`);
    }
  });

  const handleCreatePlan = (e: React.FormEvent) => {
    e.preventDefault();
    createPlanMutation.mutate(planForm);
  };

  const handleCreatePromo = (e: React.FormEvent) => {
    e.preventDefault();
    createPromoMutation.mutate(promoForm);
  };

  const deletePlanMutation = useMutation({
    mutationFn: async (id: number) => {
      await api.delete(`/admin/plans/${id}/`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["adminPlans"] });
      queryClient.invalidateQueries({ queryKey: ["plans"] });
      alert("Тарифный план удалён!");
    },
    onError: (error: any) => {
      alert(`Ошибка удаления: ${error?.response?.data?.error || error.message}`);
    }
  });

  const deletePromoMutation = useMutation({
    mutationFn: async (id: number) => {
      await api.delete(`/admin/promotions/${id}/`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["adminPromotions"] });
      alert("Промо-код удалён!");
    },
    onError: (error: any) => {
      alert(`Ошибка удаления: ${error?.response?.data?.error || error.message}`);
    }
  });

  const handleDeletePlan = (id: number) => {
    if (confirm("Вы уверены, что хотите удалить этот тарифный план?")) {
      deletePlanMutation.mutate(id);
    }
  };

  const handleDeletePromo = (id: number) => {
    if (confirm("Вы уверены, что хотите удалить этот промо-код?")) {
      deletePromoMutation.mutate(id);
    }
  };

  const updateUserMutation = useMutation({
    mutationFn: async ({ id, data }: { id: number; data: any }) => {
      const response = await api.patch(`/users/${id}/`, data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["adminUsers"] });
      setEditingUser(null);
      alert("Пользователь обновлён!");
    },
    onError: (error: any) => {
      alert(`Ошибка обновления: ${error?.response?.data?.error || error.message}`);
    }
  });

  const deleteUserMutation = useMutation({
    mutationFn: async (id: number) => {
      await api.delete(`/users/${id}/`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["adminUsers"] });
      alert("Пользователь удалён!");
    },
    onError: (error: any) => {
      alert(`Ошибка удаления: ${error?.response?.data?.error || error.message}`);
    }
  });

  const handleUpdateUser = (user: User) => {
    setEditingUser(user);
  };

  const handleSaveUser = (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingUser) return;

    const formData = new FormData(e.target as HTMLFormElement);
    const data = {
      role: formData.get("role") as string,
      balance: formData.get("balance") as string,
      email: formData.get("email") as string,
    };

    updateUserMutation.mutate({ id: editingUser.id, data });
  };

  const handleDeleteUser = (id: number, username: string) => {
    if (confirm(`Вы уверены, что хотите удалить пользователя "${username}"? Это действие необратимо!`)) {
      deleteUserMutation.mutate(id);
    }
  };

  const createUserMutation = useMutation({
    mutationFn: async (data: any) => {
      // Сначала создаём пользователя через register endpoint
      // Явно формируем данные для регистрации, включая password_confirm
      const registerData = {
        username: data.username,
        email: data.email,
        password: data.password,
        password_confirm: data.password_confirm,
        role: data.role
      };
      
      const response = await api.post("/users/register/", registerData);
      const newUser = response.data;
      
      // Если указан баланс, обновляем его
      if (data.balance && parseFloat(data.balance) !== 0) {
        await api.patch(`/users/${newUser.id}/`, { balance: data.balance });
      }
      
      return newUser;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["adminUsers"] });
      setUserForm({
        username: "",
        email: "",
        password: "",
        password_confirm: "",
        role: "user",
        balance: "0.00"
      });
      setShowCreateUser(false);
      alert("Пользователь создан!");
    },
    onError: (error: any) => {
      const errorMessage = error?.response?.data;
      if (typeof errorMessage === 'object') {
        const errors = Object.entries(errorMessage)
          .map(([key, value]: [string, any]) => `${key}: ${Array.isArray(value) ? value.join(', ') : value}`)
          .join('\n');
        alert(`Ошибка создания: ${errors}`);
      } else {
        alert(`Ошибка создания: ${error?.response?.data?.error || error.message}`);
      }
    }
  });

  const handleCreateUser = (e: React.FormEvent) => {
    e.preventDefault();
    if (userForm.password !== userForm.password_confirm) {
      alert("Пароли не совпадают!");
      return;
    }
    createUserMutation.mutate(userForm);
  };

  return (
    <div className="grid">
      <Card>
        <div style={{ display: "flex", gap: "12px", marginBottom: "24px" }}>
          <Button
            onClick={() => setActiveTab("plans")}
            style={{
              background: activeTab === "plans" ? "var(--accent)" : "transparent"
            }}
          >
            Тарифные планы
          </Button>
          <Button
            onClick={() => setActiveTab("promotions")}
            style={{
              background: activeTab === "promotions" ? "var(--accent)" : "transparent"
            }}
          >
            Промо-коды
          </Button>
          <Button
            onClick={() => setActiveTab("users")}
            style={{
              background: activeTab === "users" ? "var(--accent)" : "transparent"
            }}
          >
            Пользователи
          </Button>
        </div>

        {activeTab === "plans" && (
          <>
            <CardTitle>Создать тарифный план</CardTitle>
            <form onSubmit={handleCreatePlan} className="form">
              <div className="form-row">
                <Label>Название</Label>
                <Input
                  value={planForm.name}
                  onChange={(e) => setPlanForm({ ...planForm, name: e.target.value })}
                  required
                />
              </div>
              <div className="form-row">
                <Label>Описание</Label>
                <Input
                  value={planForm.description}
                  onChange={(e) => setPlanForm({ ...planForm, description: e.target.value })}
                  required
                />
              </div>
              <div className="form-row">
                <Label>Цена (руб.)</Label>
                <Input
                  type="number"
                  step="0.01"
                  value={planForm.price}
                  onChange={(e) => setPlanForm({ ...planForm, price: e.target.value })}
                  required
                />
              </div>
              <div className="form-row">
                <Label>Период</Label>
                <div style={{ display: "flex", gap: "8px" }}>
                  <Input
                    type="number"
                    value={planForm.billing_cycle_value}
                    onChange={(e) => setPlanForm({ ...planForm, billing_cycle_value: e.target.value })}
                    required
                    style={{ flex: 1 }}
                  />
                  <select
                    value={planForm.billing_cycle_unit}
                    onChange={(e) => setPlanForm({ ...planForm, billing_cycle_unit: e.target.value })}
                    style={{
                      padding: "8px 10px",
                      borderRadius: "999px",
                      border: "1px solid rgba(31, 41, 55, 0.9)",
                      background: "rgba(15, 23, 42, 0.9)",
                      color: "var(--text)",
                      fontSize: "14px"
                    }}
                  >
                    <option value="minutes">Минут</option>
                    <option value="hours">Часов</option>
                    <option value="days">Дней</option>
                    <option value="months">Месяцев</option>
                    <option value="years">Лет</option>
                  </select>
                </div>
              </div>
              <div className="form-row">
                <Label>Features (JSON)</Label>
                <Input
                  value={planForm.features}
                  onChange={(e) => setPlanForm({ ...planForm, features: e.target.value })}
                  placeholder='{"storage_gb": 100}'
                />
              </div>
              <Button type="submit" disabled={createPlanMutation.isPending}>
                {createPlanMutation.isPending ? "Создание..." : "Создать план"}
              </Button>
            </form>

            <CardSubtitle style={{ marginTop: "32px" }}>Существующие планы</CardSubtitle>
            <div className="list">
              {plans?.map((plan) => (
                <div key={plan.id} className="list-item">
                  <div style={{ flex: 1 }}>
                    <div className="list-title">{plan.name}</div>
                    <div className="list-subtitle">{plan.description}</div>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
                    <div className="list-tag">{plan.price} ₽</div>
                    <Button
                      onClick={() => handleDeletePlan(plan.id)}
                      disabled={deletePlanMutation.isPending}
                      style={{
                        padding: "4px 10px",
                        fontSize: "12px",
                        background: "var(--danger)",
                        color: "white"
                      }}
                    >
                      Удалить
                    </Button>
                  </div>
                </div>
              )) || <div className="muted">Нет планов</div>}
            </div>
          </>
        )}

        {activeTab === "promotions" && (
          <>
            <CardTitle>Создать промо-код</CardTitle>
            <form onSubmit={handleCreatePromo} className="form">
              <div className="form-row">
                <Label>Код</Label>
                <Input
                  value={promoForm.code}
                  onChange={(e) => setPromoForm({ ...promoForm, code: e.target.value.toUpperCase() })}
                  required
                />
              </div>
              <div className="form-row">
                <Label>Название</Label>
                <Input
                  value={promoForm.name}
                  onChange={(e) => setPromoForm({ ...promoForm, name: e.target.value })}
                  required
                />
              </div>
              <div className="form-row">
                <Label>Описание</Label>
                <Input
                  value={promoForm.description}
                  onChange={(e) => setPromoForm({ ...promoForm, description: e.target.value })}
                  required
                />
              </div>
              <div className="form-row">
                <Label>Скидка % (или фиксированная)</Label>
                <div style={{ display: "flex", gap: "8px" }}>
                  <Input
                    type="number"
                    step="0.01"
                    value={promoForm.discount_percent}
                    onChange={(e) => setPromoForm({ ...promoForm, discount_percent: e.target.value })}
                    placeholder="Процент"
                  />
                  <Input
                    type="number"
                    step="0.01"
                    value={promoForm.discount_fixed}
                    onChange={(e) => setPromoForm({ ...promoForm, discount_fixed: e.target.value })}
                    placeholder="Фиксированная сумма"
                  />
                </div>
              </div>
              <div className="form-row">
                <Label>Действует с</Label>
                <Input
                  type="datetime-local"
                  value={promoForm.valid_from}
                  onChange={(e) => setPromoForm({ ...promoForm, valid_from: e.target.value })}
                  required
                />
              </div>
              <div className="form-row">
                <Label>Действует до</Label>
                <Input
                  type="datetime-local"
                  value={promoForm.valid_until}
                  onChange={(e) => setPromoForm({ ...promoForm, valid_until: e.target.value })}
                  required
                />
              </div>
              <div className="form-row">
                <Label>Максимум использований</Label>
                <Input
                  type="number"
                  value={promoForm.max_uses}
                  onChange={(e) => setPromoForm({ ...promoForm, max_uses: e.target.value })}
                  required
                />
              </div>
              <Button type="submit" disabled={createPromoMutation.isPending}>
                {createPromoMutation.isPending ? "Создание..." : "Создать промо-код"}
              </Button>
            </form>

            <CardSubtitle style={{ marginTop: "32px" }}>Существующие промо-коды</CardSubtitle>
            <div className="list">
              {promotions?.map((promo) => (
                <div key={promo.id} className="list-item">
                  <div style={{ flex: 1 }}>
                    <div className="list-title">{promo.code} - {promo.name}</div>
                    <div className="list-subtitle">{promo.description}</div>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
                    <div className="list-tag">
                      {promo.discount_percent ? `${promo.discount_percent}%` : `${promo.discount_fixed} ₽`}
                    </div>
                    <Button
                      onClick={() => handleDeletePromo(promo.id)}
                      disabled={deletePromoMutation.isPending}
                      style={{
                        padding: "4px 10px",
                        fontSize: "12px",
                        background: "var(--danger)",
                        color: "white"
                      }}
                    >
                      Удалить
                    </Button>
                  </div>
                </div>
              )) || <div className="muted">Нет промо-кодов</div>}
            </div>
          </>
        )}

        {activeTab === "users" && (
          <>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "24px" }}>
              <CardTitle style={{ margin: 0 }}>Управление пользователями</CardTitle>
              <Button
                onClick={() => setShowCreateUser(!showCreateUser)}
                style={{
                  padding: "6px 14px",
                  fontSize: "14px"
                }}
              >
                {showCreateUser ? "Отмена" : "+ Создать пользователя"}
              </Button>
            </div>

            {showCreateUser && (
              <Card style={{ marginBottom: "24px", border: "1px solid var(--accent)" }}>
                <CardTitle>Создать нового пользователя</CardTitle>
                <form onSubmit={handleCreateUser} className="form">
                  <div className="form-row">
                    <Label>Имя пользователя</Label>
                    <Input
                      value={userForm.username}
                      onChange={(e) => setUserForm({ ...userForm, username: e.target.value })}
                      required
                    />
                  </div>
                  <div className="form-row">
                    <Label>Email</Label>
                    <Input
                      type="email"
                      value={userForm.email}
                      onChange={(e) => setUserForm({ ...userForm, email: e.target.value })}
                      required
                    />
                  </div>
                  <div className="form-row">
                    <Label>Пароль</Label>
                    <Input
                      type="password"
                      value={userForm.password}
                      onChange={(e) => setUserForm({ ...userForm, password: e.target.value })}
                      required
                      minLength={8}
                    />
                  </div>
                  <div className="form-row">
                    <Label>Подтверждение пароля</Label>
                    <Input
                      type="password"
                      value={userForm.password_confirm}
                      onChange={(e) => setUserForm({ ...userForm, password_confirm: e.target.value })}
                      required
                      minLength={8}
                    />
                  </div>
                  <div className="form-row">
                    <Label>Роль</Label>
                    <select
                      value={userForm.role}
                      onChange={(e) => setUserForm({ ...userForm, role: e.target.value })}
                      required
                      style={{
                        width: "100%",
                        padding: "8px 10px",
                        borderRadius: "999px",
                        border: "1px solid rgba(31, 41, 55, 0.9)",
                        background: "rgba(15, 23, 42, 0.9)",
                        color: "var(--text)",
                        fontSize: "14px"
                      }}
                    >
                      <option value="user">Пользователь</option>
                      <option value="admin">Администратор</option>
                    </select>
                  </div>
                  <div className="form-row">
                    <Label>Начальный баланс (руб.)</Label>
                    <Input
                      type="number"
                      step="0.01"
                      value={userForm.balance}
                      onChange={(e) => setUserForm({ ...userForm, balance: e.target.value })}
                      required
                    />
                  </div>
                  <Button type="submit" disabled={createUserMutation.isPending}>
                    {createUserMutation.isPending ? "Создание..." : "Создать пользователя"}
                  </Button>
                </form>
              </Card>
            )}

            <div className="list" style={{ marginTop: "24px" }}>
              {users?.map((user) => (
                <div key={user.id} className="list-item">
                  <div style={{ flex: 1 }}>
                    <div className="list-title">
                      {user.username}
                      {user.is_admin && <span style={{ marginLeft: "8px", color: "var(--accent)" }}>👑</span>}
                    </div>
                    <div className="list-subtitle">
                      {user.email} • Роль: {user.role === "admin" ? "Администратор" : "Пользователь"} • Баланс: {user.balance} ₽
                    </div>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                    <Button
                      onClick={() => handleUpdateUser(user)}
                      style={{
                        padding: "4px 10px",
                        fontSize: "12px"
                      }}
                    >
                      Редактировать
                    </Button>
                    {!user.is_superuser && (
                      <Button
                        onClick={() => handleDeleteUser(user.id, user.username)}
                        disabled={deleteUserMutation.isPending}
                        style={{
                          padding: "4px 10px",
                          fontSize: "12px",
                          background: "var(--danger)",
                          color: "white"
                        }}
                      >
                        Удалить
                      </Button>
                    )}
                  </div>
                </div>
              )) || <div className="muted">Нет пользователей</div>}
            </div>

            {editingUser && (
              <Card style={{ marginTop: "24px", border: "1px solid var(--accent)" }}>
                <CardTitle>Редактирование пользователя: {editingUser.username}</CardTitle>
                <form onSubmit={handleSaveUser} className="form">
                  <div className="form-row">
                    <Label>Email</Label>
                    <Input
                      name="email"
                      type="email"
                      defaultValue={editingUser.email}
                      required
                    />
                  </div>
                  <div className="form-row">
                    <Label>Роль</Label>
                    <select
                      name="role"
                      defaultValue={editingUser.role}
                      required
                      style={{
                        width: "100%",
                        padding: "8px 10px",
                        borderRadius: "999px",
                        border: "1px solid rgba(31, 41, 55, 0.9)",
                        background: "rgba(15, 23, 42, 0.9)",
                        color: "var(--text)",
                        fontSize: "14px"
                      }}
                    >
                      <option value="user">Пользователь</option>
                      <option value="admin">Администратор</option>
                    </select>
                  </div>
                  <div className="form-row">
                    <Label>Баланс (руб.)</Label>
                    <Input
                      name="balance"
                      type="number"
                      step="0.01"
                      defaultValue={editingUser.balance}
                      required
                    />
                  </div>
                  <div style={{ display: "flex", gap: "8px" }}>
                    <Button type="submit" disabled={updateUserMutation.isPending}>
                      {updateUserMutation.isPending ? "Сохранение..." : "Сохранить"}
                    </Button>
                    <Button
                      type="button"
                      onClick={() => setEditingUser(null)}
                      style={{ background: "transparent" }}
                    >
                      Отмена
                    </Button>
                  </div>
                </form>
              </Card>
            )}
          </>
        )}
      </Card>
    </div>
  );
}


