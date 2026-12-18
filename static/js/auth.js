
// =======================================
// MED04 AUTHENTICATION FORM INTERACTIONS
// =======================================

// Show / hide login password

const togglePassword = document.getElementById("togglePassword");

if (togglePassword) {

    togglePassword.addEventListener("click", function () {

        const password = document.getElementById("password");

        const visible = password.type === "text";

        password.type = visible ? "password" : "text";

        this.textContent = visible ? "Show" : "Hide";

    });

}


// =======================================
// FORGOT PASSWORD
// =======================================

function showForgotMessage(event) {

    event.preventDefault();

    alert(
        "Please contact the MED04 administrator " +
        "to reset your password. Password recovery " +
        "has not yet been configured."
    );

}


// =======================================
// REGISTRATION ROLE FIELDS
// =======================================

const registerRole = document.getElementById("registerRole");

if (registerRole) {

    registerRole.addEventListener("change", function () {

        const doctorFields = document.getElementById("doctorFields");

        const registrationNumber =
            document.getElementById("registrationNumber");

        const isDoctor = this.value === "doctor";

        doctorFields.hidden = !isDoctor;

        registrationNumber.required = isDoctor;

    });

}


// =======================================
// REGISTRATION PASSWORD VALIDATION
// =======================================

const registerForm = document.getElementById("registerForm");

if (registerForm) {

    registerForm.addEventListener("submit", function (event) {

        const password =
            document.getElementById("newPassword").value;

        const confirmPassword =
            document.getElementById("confirmPassword").value;

        const message =
            document.getElementById("passwordMessage");

        if (password.length < 8) {

            event.preventDefault();

            message.textContent =
                "Password must contain at least 8 characters.";

            message.style.color = "#dc2626";

            return;
        }

        if (password !== confirmPassword) {

            event.preventDefault();

            message.textContent =
                "Passwords do not match.";

            message.style.color = "#dc2626";

            return;
        }

        message.textContent = "";

    });

}
