
// =========================
// STATISTICS ANIMATION
// =========================

const cards = document.querySelectorAll(".stat-card");
const counters = document.querySelectorAll(".counter");


function animateCounter(counter) {

    const target = Number(counter.dataset.target);

    const duration = 2000;

    const startTime = performance.now();


    function updateNumber(currentTime) {

        const elapsedTime = currentTime - startTime;

        const progress = Math.min(elapsedTime / duration, 1);

        // Smooth animation
        const easedProgress = 1 - Math.pow(1 - progress, 4);

        const currentNumber = Math.floor(easedProgress * target);

        counter.textContent = currentNumber.toLocaleString("en-US");


        if (progress < 1) {

            requestAnimationFrame(updateNumber);

        } else {

            counter.textContent = target.toLocaleString("en-US");

        }

    }


    requestAnimationFrame(updateNumber);

}


// =========================
// SCROLL ANIMATION
// =========================

const statisticsSection = document.querySelector(".statistics");


if (statisticsSection) {

    const statisticsObserver = new IntersectionObserver(

        (entries, observer) => {

            entries.forEach(entry => {

                if (entry.isIntersecting) {

                    // Show the statistic cards
                    cards.forEach(card => {
                        card.classList.add("show");
                    });


                    // Start counting the numbers
                    counters.forEach(counter => {
                        animateCounter(counter);
                    });


                    // Run the animation only once
                    observer.unobserve(entry.target);

                }

            });

        },

        {
            threshold: 0.25
        }

    );


    statisticsObserver.observe(statisticsSection);

}

