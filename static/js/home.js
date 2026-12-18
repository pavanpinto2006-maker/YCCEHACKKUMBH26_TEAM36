
// =====================================
// MED04 FRONT PAGE JAVASCRIPT
// =====================================

const menuToggle = document.getElementById("menuToggle");

const navigation = document.getElementById("navigation");

if (menuToggle && navigation) {

    menuToggle.addEventListener("click", function () {

        navigation.classList.toggle("active");

    });

    // Close mobile menu after selecting a link

    navigation.querySelectorAll("a").forEach(link => {

        link.addEventListener("click", function () {

            navigation.classList.remove("active");

        });

    });

}
