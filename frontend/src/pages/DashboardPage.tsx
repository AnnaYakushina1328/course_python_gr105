import { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { Card, CardTitle, CardSubtitle, Badge, Button, Input, Label } from "../components/ui";
import {
  fetchPlans,
  fetchSubscriptions,
  fetchNotifications,
  fetchCurrentUser,
  createSubscription,
  cancelSubscription,
  toggleAutoRenew,
  depositBalance,
  validatePromoCode,
  Plan,
  Subscription,
  Notification,
  User
} from "../api/client";

export function DashboardPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [selectedPlan, setSelectedPlan] = useState<number | null>(null);
  const [promoCode, setPromoCode] = useState("");
  const [depositAmount, setDepositAmount] = useState("");
  const [showDeposit, setShowDeposit] = useState(false);

  const { 
    data: currentUser, 
    error: currentUserError 
  } = useQuery<User>({
    queryKey: ["currentUser"],
    queryFn: fetchCurrentUser,
    retry: false
  });

  const { 
    data: plans, 
    isLoading: plansLoading, 
    error: plansError 
  } = useQuery<Plan[]>({
    queryKey: ["plans"],
    queryFn: fetchPlans,
    retry: 1
  });

  const { 
    data: subscriptions, 
    isLoading: subsLoading, 
    error: subsError 
  } = useQuery<Subscription[]>({
    queryKey: ["subscriptions"],
    queryFn: fetchSubscriptions,
    retry: 1
  });

  console.log(plans)

  const { 
    data: notifications, 
    isLoading: notifsLoading, 
    error: notifsError 
  } = useQuery<Notification[]>({
    queryKey: ["notifications"],
    queryFn: fetchNotifications,
    retry: 1
  });

  useEffect(() => {
    const handleError = (error: any) => {
      if (error?.response?.status === 401 || error?.response?.status === 403) {
        navigate("/login");
      }
    };

    if (plansError) handleError(plansError);
    if (subsError) handleError(subsError);
    if (notifsError) handleError(notifsError);
    if (currentUserError) handleError(currentUserError);
  }, [plansError, subsError, notifsError, currentUserError, navigate]);
  const createSubscriptionMutation = useMutation({
    mutationFn: ({ planId, promoCode }: { planId: number; promoCode?: string }) =>
      createSubscription(planId, promoCode),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
      queryClient.invalidateQueries({ queryKey: ["currentUser"] });
      queryClient.invalidateQueries({ queryKey: ["notifications"] });



      setSelectedPlan(null);
      setPromoCode("");
      alert("Подписка успешно оформлена!");
    },
    onError: (error: any) => {
      alert(`Ошибка: ${error?.response?.data?.error || error.message}`);
    }
  });

  const cancelSubscriptionMutation = useMutation({
    mutationFn: (subscriptionId: number) => cancelSubscription(subscriptionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
      alert("Подписка отменена!");
    },
    onError: (error: any) => {
      alert(`Ошибка: ${error?.response?.data?.error || error.message}`);
    }
  });

  const toggleAutoRenewMutation = useMutation({
    mutationFn: (subscriptionId: number) => toggleAutoRenew(subscriptionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
    },
    onError: (error: any) => {
      alert(`Ошибка: ${error?.response?.data?.error || error.message}`);
    }
  });

  const depositMutation = useMutation({
    mutationFn: (amount: string) => depositBalance(amount),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["currentUser"] });
      setDepositAmount("");
      setShowDeposit(false);
      alert("Баланс успешно пополнен!");
    },
    onError: (error: any) => {
      alert(`Ошибка: ${error?.response?.data?.error || error.message}`);
    }
  });

  const handleCreateSubscription = (planId: number) => {
    if (promoCode) {
      // Валидация промо-кода перед созданием
      validatePromoCode(promoCode)
        .then((result) => {
          if (result.is_valid) {
            createSubscriptionMutation.mutate({ planId, promoCode });
          } else {
            alert(`Промо-код недействителен: ${result.error || "Неизвестная ошибка"}`);
          }
        })
        .catch(() => {
          createSubscriptionMutation.mutate({ planId, promoCode });
        });
    } else {
      createSubscriptionMutation.mutate({ planId });
    }
  };

  const handleDeposit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!depositAmount || parseFloat(depositAmount) <= 0) {
      alert("Введите корректную сумму!");
      return;
    }
    depositMutation.mutate(depositAmount);
  };

  const formatPeriod = (plan: any) => {
    if (!plan) return '';
    
    const unitMap: {[key: string]: string} = {
      'minutes': 'мин.',
      'hours': 'час.', 
      'days': 'дн.'
    };
    
    return `${plan.billing_cycle_value} ${unitMap[plan.billing_cycle_unit] || 'дн.'}`;
  };

  const isLoading = plansLoading || subsLoading || notifsLoading;

  if (isLoading) {
    return (
      <div className="centered">
        <div className="muted">Загрузка...</div>
      </div>
    );
  }

  return (
    <div className="grid">
      <Card>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px" }}>
          <div>
            <CardTitle style={{ margin: 0 }}>Мой баланс</CardTitle>
            <CardSubtitle style={{ margin: "4px 0 0" }}>
              {currentUser ? `${currentUser.balance} ₽` : "Загрузка..."}
            </CardSubtitle>
          </div>
          <Button
            onClick={() => setShowDeposit(!showDeposit)}
            style={{ padding: "6px 14px", fontSize: "14px" }}
          >
            {showDeposit ? "Отмена" : "Пополнить"}
          </Button>
        </div>

        {showDeposit && (
          <form onSubmit={handleDeposit} className="form" style={{ 
            marginTop: "12px", 
            padding: "14px 16px", 
            background: "rgba(15, 23, 42, 0.6)", 
            borderRadius: "10px",
            border: "1px solid rgba(59, 130, 246, 0.2)"
          }}>
            <div className="form-row" style={{ marginBottom: "8px" }}>
              <Label style={{ fontSize: "12px", marginBottom: "6px" }}>Сумма пополнения (руб.)</Label>
              <Input
                type="number"
                step="0.01"
                min="0.01"
                value={depositAmount}
                onChange={(e) => setDepositAmount(e.target.value)}
                placeholder="1000.00"
                required
                style={{ fontSize: "14px", padding: "6px 10px" }}
              />
            </div>
            <div style={{ display: "flex", gap: "8px" }}>
              <Button 
                type="submit" 
                disabled={depositMutation.isPending}
                style={{ flex: 1, padding: "6px 12px", fontSize: "13px" }}
              >
                {depositMutation.isPending ? "Пополнение..." : "Пополнить"}
              </Button>
            </div>
          </form>
        )}
      </Card>

      <Card>
        <CardTitle>Тарифные планы</CardTitle>
        <CardSubtitle>Доступные варианты подписки</CardSubtitle>
        <div className="list">
          {plansError ? (
            <div className="error">Ошибка загрузки планов</div>
          ) : plans && plans.length > 0 ? (
            plans.map((plan) => (
              <div key={plan.id} className="list-item" style={{ flexDirection: "column", alignItems: "stretch" }}>
                <div style={{ flex: 1, marginBottom: "12px" }}>
                  <div className="list-title">
                    {plan.name}{" "}
                    {!plan.is_active && <Badge>Неактивен</Badge>}
                  </div>
                  <div className="list-subtitle" style={{ marginTop: "4px" }}>{plan.description}</div>
                    <div className="list-tag" style={{ marginTop: "6px" }}>
                      {plan.price} ₽ / {plan.billing_cycle_value} {
                        plan.billing_cycle_unit === 'minutes' ? 'мин.' :
                        plan.billing_cycle_unit === 'hours' ? 'час.' :
                        plan.billing_cycle_unit === 'days' ? 'дн.' :
                        plan.billing_cycle_unit === 'months' ? 'мес.' :
                        'лет'
                      }
                    </div>
                </div>
                {plan.is_active && (
                  <Button
                    onClick={() => setSelectedPlan(plan.id)}
                    disabled={createSubscriptionMutation.isPending || selectedPlan === plan.id}
                    style={{ 
                      padding: "8px 16px", 
                      fontSize: "13px",
                      width: "100%",
                      marginTop: "8px"
                    }}
                  >
                    {selectedPlan === plan.id ? "Выбран" : "Оформить"}
                  </Button>
                )}
              </div>
            ))
          ) : (
            <div className="muted">Нет данных по планам</div>
          )}
        </div>

        {selectedPlan && (
          <div style={{ 
            marginTop: "20px", 
            padding: "14px 16px", 
            background: "rgba(59, 130, 246, 0.08)", 
            borderRadius: "10px", 
            border: "1px solid rgba(59, 130, 246, 0.3)"
          }}>
            <Label style={{ 
              marginBottom: "8px", 
              display: "block", 
              fontSize: "12px",
              color: "var(--text-muted)"
            }}>
              Промо-код (необязательно)
            </Label>
            <div style={{ display: "flex", flexDirection: "column", gap: "8px", alignItems: "center" }}>
              <Input
                value={promoCode}
                onChange={(e) => setPromoCode(e.target.value.toUpperCase())}
                placeholder="Введите промо-код"
                style={{ 
                  flex: 1, 
                  fontSize: "13px",
                  padding: "6px 10px",
                  width: "100%"
                }}
              />
              <Button
                onClick={() => {
                  setSelectedPlan(null);
                  setPromoCode("");
                }}
                style={{ 
                  background: "transparent",
                  padding: "6px 10px",
                  fontSize: "12px",
                  whiteSpace: "nowrap",
                  width: "100%"
                }}
              >
                Отмена
              </Button>
              <Button
                onClick={() => handleCreateSubscription(selectedPlan)}
                disabled={createSubscriptionMutation.isPending}
                style={{
                  padding: "6px 14px",
                  fontSize: "13px",
                  whiteSpace: "nowrap",
                  width: "100%"
                }}
              >
                {createSubscriptionMutation.isPending ? "Оформление..." : "Оформить"}
              </Button>
            </div>
          </div>
        )}
      </Card>

      <Card>
        <CardTitle>Мои подписки</CardTitle>
        <CardSubtitle>Статус ваших активных подписок</CardSubtitle>
        <div className="list">
          {subsError ? (
            <div className="error">Ошибка загрузки подписок</div>
          ) : subscriptions && subscriptions.length > 0 ? (
            subscriptions.map((sub) => (
              <div key={sub.id} className="list-item">
                <div style={{ flex: 1, width: "100%" }}>
                  <div className="list-title">
                    {sub.plan?.name || "Неизвестный план"}
                    {sub.status === "active" && <Badge style={{ marginLeft: "8px" }}>Активна</Badge>}
                    {sub.status === "cancelled" && <Badge style={{ marginLeft: "8px", background: "var(--danger)" }}>Отменена</Badge>}
                  </div>
                  <div className="list-subtitle">
                    Статус: {sub.status === "active" ? "Активна" : sub.status === "cancelled" ? "Отменена" : sub.status}
                    {sub.plan && ` • ${sub.plan.price} ₽ / ${formatPeriod(sub.plan)}`}
                  </div>
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: "8px", width: "100%" }}>
                  <div className="list-tag" style={{ fontSize: "12px" }}>
                    {sub.auto_renew ? "🔄 Автопродление" : "⏸ Без автопродления"}
                  </div>
                  {sub.status === "active" && (
                    <div style={{ display: "flex", gap: "6px", width: "100%"}}>
                      <Button
                        onClick={() => toggleAutoRenewMutation.mutate(sub.id)}
                        disabled={toggleAutoRenewMutation.isPending}
                        style={{
                          padding: "4px 10px",
                          fontSize: "11px",
                          background: "transparent",
                          border: "1px solid var(--border)",
                          width: "100%"
                        }}
                      >
                        {sub.auto_renew ? "Отключить автопродление" : "Включить автопродление"}
                      </Button>
                      <Button
                        onClick={() => {
                          if (confirm("Вы уверены, что хотите отменить подписку?")) {
                            cancelSubscriptionMutation.mutate(sub.id);
                          }
                        }}
                        disabled={cancelSubscriptionMutation.isPending}
                        style={{
                          padding: "4px 10px",
                          fontSize: "11px",
                          background: "var(--danger)",
                          color: "white"
                        }}
                      >
                        Отменить
                      </Button>
                    </div>
                  )}
                </div>
              </div>
            ))
          ) : (
            <div className="muted">Подписок пока нет</div>
          )}
        </div>
      </Card>

      <Card>
        <CardTitle>Уведомления</CardTitle>
        <CardSubtitle>Последние события по подпискам</CardSubtitle>
        <div className="list">
          {notifsError ? (
            <div className="error">Ошибка загрузки уведомлений</div>
          ) : notifications && notifications.length > 0 ? (
            notifications.map((n) => (
              <div key={n.id} className="list-item">
                <div>
                  <div className="list-title">
                    {n.title} {!n.is_read && <Badge>Новое</Badge>}
                  </div>
                  <div className="list-subtitle">{n.message}</div>
                </div>
              </div>
            ))
          ) : (
            <div className="muted">Нет уведомлений</div>
          )}
        </div>
      </Card>
    </div>
  );
}


