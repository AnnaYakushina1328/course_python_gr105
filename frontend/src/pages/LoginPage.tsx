import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Card, CardTitle, CardSubtitle, Button, Input, Label } from "../components/ui";
import { api } from "../api/client";

export function LoginPage() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      // Используем API endpoint для логина
      await api.post("/users/login/", {
        username,
        password
      });
      navigate("/");
    } catch (err: any) {
      console.error(err);
      const errorMessage = err?.response?.data?.error || "Не удалось войти. Проверьте логин и пароль.";
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="centered">
      <Card>
        <CardTitle>Вход</CardTitle>
        <CardSubtitle>Используйте учетные данные Django пользователя</CardSubtitle>
        <form onSubmit={handleSubmit} className="form">
          <div className="form-row">
            <Label>Логин</Label>
            <Input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="username"
              required
            />
          </div>
          <div className="form-row">
            <Label>Пароль</Label>
            <Input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
            />
          </div>
          {error && <div className="error">{error}</div>}
          <Button type="submit" disabled={loading}>
            {loading ? "Входим..." : "Войти"}
          </Button>
        </form>
      </Card>
    </div>
  );
}


