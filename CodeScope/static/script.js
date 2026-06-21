console.log("JS loaded");
document.addEventListener("DOMContentLoaded", function () {


/* =========================
   SPLASH (Typing Effect)
========================= */

const codedText = "C0d3Sc0p3";
const normalText = "CodeScope";

let index = 0;
const title = document.getElementById("typing");

function typeCode() {
    if (index < codedText.length) {
        title.innerHTML += codedText.charAt(index);
        index++;
        setTimeout(typeCode, 100);
    } else {
        setTimeout(flipText, 700);
    }
}

function flipText() {
    title.classList.add("flip");

    setTimeout(() => {
        title.innerHTML = normalText;
    }, 400);

    // Move to intro
    setTimeout(() => {
        document.getElementById("splash").style.display = "none";

        const intro = document.getElementById("intro");
        intro.style.display = "block";

        startSlides(); // start intro animation
    }, 1200);
}

typeCode();


/* =========================
   INTRO (Slides)
========================= */

const slides = document.querySelectorAll(".slide");
let currentSlide = 0;
let slideInterval;

function showSlide(index) {
    slides.forEach(slide => slide.classList.remove("active"));
    slides[index].classList.add("active");
}

function autoSlide() {
    currentSlide++;

    if (currentSlide >= slides.length) {
        clearInterval(slideInterval);
        goToLogin();
        return;
    }

    showSlide(currentSlide);
}

function startSlides() {
    showSlide(0);
    slideInterval = setInterval(autoSlide, 3000);
}


/* =========================
   GO TO LOGIN
========================= */

function goToLogin() {
    const intro = document.getElementById("intro");
    const container = document.getElementById("container");

    intro.style.opacity = "0";
    intro.style.transition = "0.6s ease";

    setTimeout(() => {
        intro.style.display = "none";

        container.classList.remove("hidden");
        container.style.opacity = "0";

        setTimeout(() => {
            container.style.opacity = "1";
        }, 100);

    }, 600);
}

// Make it global for button
window.goToLogin = goToLogin;


/* =========================
   LOGIN / SIGNUP TOGGLE
========================= */

const container = document.getElementById("container");
const signUp = document.getElementById("signUp");
const signIn = document.getElementById("signIn");

if (signUp && signIn) {
    signUp.addEventListener("click", () => {
        container.classList.add("right-panel-active");
    });

    signIn.addEventListener("click", () => {
        container.classList.remove("right-panel-active");
    });
}

// Mobile toggle
window.toggleMobile = function () {
    container.classList.toggle("right-panel-active");
};


/* =========================
   FORM HANDLING
========================= */

window.handleForm = function (event, msg) {
    event.preventDefault();

    const btn = event.target.querySelector(".btn");
    const originalText = btn.innerHTML;

    // Loading animation
    btn.innerHTML = '<i class="fas fa-circle-notch fa-spin"></i>';

    setTimeout(() => {
        btn.innerHTML = originalText;
        showMessage(msg);
    }, 1200);
};


/* =========================
   MESSAGE BOX
========================= */

function showMessage(text) {
    const box = document.getElementById("message-box");

    if (!box) return;

    box.innerText = text;
    box.classList.add("show");

    setTimeout(() => {
        box.classList.remove("show");
    }, 3000);
}


});
const urlParams = new URLSearchParams(window.location.search);
const message = urlParams.get('msg');

if (message) {
    const box = document.getElementById("message-box");
     if(box) {
    box.innerText = message;
    box.style.display = "block";

    //setTimeout(() => {
    //    box.style.display = "none";
   // }, 3000);
} 
}




