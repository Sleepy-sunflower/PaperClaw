import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { saveToken } from "../auth";

type Status = "idle" | "loading" | "error";

export function LoginPage(): JSX.Element {
  const navigate = useNavigate();
  const [loginStatus, setLoginStatus] = useState<Status>("idle");
  const [loginError, setLoginError] = useState("");
  const [registerStatus, setRegisterStatus] = useState<Status>("idle");
  const [registerError, setRegisterError] = useState("");

  async function onLogin(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (loginStatus === "loading") return;
    const form = new FormData(event.currentTarget);
    setLoginStatus("loading");
    setLoginError("");
    let response: Response;
    try {
      response = await fetch("/api/v1/sessions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: form.get("username"),
          password: form.get("password"),
        }),
      });
    } catch {
      setLoginStatus("error");
      setLoginError("登录没有成功。网络可能中断。留在此页再试。");
      return;
    }
    if (!response.ok) {
      setLoginStatus("error");
      setLoginError(
        "登录没有成功。用户名或密码不正确。按上面的规则重新输入后再试。",
      );
      return;
    }
    const body = (await response.json()) as { data: { token: string } };
    saveToken(body.data.token);
    navigate("/library");
  }

  async function onRegister(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (registerStatus === "loading") return;
    const form = new FormData(event.currentTarget);
    setRegisterStatus("loading");
    setRegisterError("");
    let response: Response;
    try {
      response = await fetch("/api/v1/users", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: form.get("username"),
          password: form.get("password"),
        }),
      });
    } catch {
      setRegisterStatus("error");
      setRegisterError("注册没有成功。网络可能中断。留在此页再试。");
      return;
    }
    if (!response.ok) {
      const body = (await response.json()) as { code?: string };
      setRegisterStatus("error");
      setRegisterError(
        body.code === "already_exists"
          ? "注册没有成功。这个用户名已经有人使用。换一个用户名再试。"
          : "注册没有成功。用户名或密码不符合要求。按上面的规则修改后再试。",
      );
      return;
    }
    setRegisterStatus("idle");
  }

  return (
    <main className="auth-page">
      <header className="auth-intro">
        <span className="eyebrow muted">从一份文献，开始新的理解</span>
        <h1>欢迎回来</h1>
        <p>登录，继续整理你的文献与阅读。</p>
      </header>
      <div className="auth-forms">
        <form className="panel auth-form" aria-label="登录" onSubmit={onLogin}>
          <h2>登录</h2>
          <p>打开属于你的文献库。</p>
          <label>
            用户名
            <input
              name="username"
              autoComplete="username"
              aria-describedby="account-rules"
            />
          </label>
          <label>
            密码
            <input
              name="password"
              type="password"
              autoComplete="current-password"
              aria-describedby="account-rules"
            />
          </label>
          <button
            className="button-primary"
            type="submit"
            disabled={loginStatus === "loading"}
          >
            登录
          </button>
          {loginStatus === "loading" ? <p role="status">正在登录。</p> : null}
          {loginStatus === "error" ? (
            <div className="feedback feedback-error" role="alert">
              {loginError}
            </div>
          ) : null}
        </form>
        <form
          className="panel auth-form"
          aria-label="注册"
          onSubmit={onRegister}
        >
          <h2>初次使用？</h2>
          <p>创建一个账号，建立个人文献库。</p>
          <label>
            用户名
            <input
              name="username"
              autoComplete="username"
              aria-describedby="account-rules"
            />
          </label>
          <label>
            密码
            <input
              name="password"
              type="password"
              autoComplete="new-password"
              aria-describedby="account-rules"
            />
          </label>
          <button type="submit" disabled={registerStatus === "loading"}>
            注册
          </button>
          {registerStatus === "loading" ? (
            <p role="status">正在注册。</p>
          ) : null}
          {registerStatus === "error" ? (
            <div className="feedback feedback-error" role="alert">
              {registerError}
            </div>
          ) : null}
        </form>
      </div>
      <div className="auth-rules" id="account-rules">
        <p>用户名：1 至 32 个字符，只含小写字母、数字和连字符。</p>
        <p>密码：1 至 72 个字符。</p>
      </div>
    </main>
  );
}
