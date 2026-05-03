const pageMode = document.body.dataset.page;
const authForm = document.getElementById("authForm");
const usernameInput = document.getElementById("usernameInput");
const passwordInput = document.getElementById("passwordInput");
const submitBtn = document.getElementById("submitBtn");
const authError = document.getElementById("authError");

if (pageMode !== "login" && pageMode !== "signup") {
  window.location.href = "/login";
}

redirectIfLoggedIn();

authForm.addEventListener("submit", handleSubmit);

async function redirectIfLoggedIn() {
  try {
    const response = await fetch("/api/auth/current");
    const data = await response.json();
    if (data.logged_in) {
      window.location.href = "/dashboard";
    }
  } catch (_err) {
    // Stay on auth page if the backend is unavailable.
  }
}

async function handleSubmit(event) {
  event.preventDefault();

  const username = usernameInput.value.trim();
  const password = passwordInput.value;

  if (!username || !password) {
    authError.textContent = "Username and password are required";
    return;
  }

  submitBtn.disabled = true;
  authError.textContent = "";

  const endpoint = pageMode === "signup" ? "/api/auth/signup" : "/api/auth/login";

  try {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password })
    });

    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || `HTTP ${response.status}`);
    }

    window.location.href = "/dashboard";
  } catch (err) {
    authError.textContent = `Error: ${String(err)}`;
  } finally {
    submitBtn.disabled = false;
  }
}
