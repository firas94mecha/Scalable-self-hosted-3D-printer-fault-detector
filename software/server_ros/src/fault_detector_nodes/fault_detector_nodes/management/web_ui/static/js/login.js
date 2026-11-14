const loginForm = document.getElementById("login-form");
const loginMessage = document.getElementById("login-message");

loginForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const passwordInput = document.getElementById("password");
    const password = passwordInput.value;

    loginMessage.textContent = "";

    try {
        // Obtain CSRF token
        const csrfResponse = await fetch("/csrf-token");

        if (!csrfResponse.ok) {
            throw new Error("Could not obtain CSRF token");
        }

        const csrfData = await csrfResponse.json();

        // Submit password
        const loginResponse = await fetch("/login", {
            method: "POST",

            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": csrfData.csrf_token
            },

            body: JSON.stringify({
                password: password
            })
        });

        const result = await loginResponse.json();

        if (!loginResponse.ok) {
            loginMessage.textContent = result.status || "Login failed";
            return;
        }

        passwordInput.value = "";
        window.location.assign("/dashboard");

    } catch (error) {
        loginMessage.textContent = error.message;
    }
});
