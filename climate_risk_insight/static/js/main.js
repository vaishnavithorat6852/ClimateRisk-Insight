document.addEventListener("DOMContentLoaded", function () {
    // Range Slider value display updates
    const renewableSlider = document.getElementById("renewable_energy");
    const renewableValue = document.getElementById("renewable_energy_value");
    if (renewableSlider && renewableValue) {
        renewableSlider.addEventListener("input", function () {
            renewableValue.textContent = this.value + "%";
        });
    }

    // Delete Assessment logic via fetch
    const deleteButtons = document.querySelectorAll(".btn-delete-assessment");
    deleteButtons.forEach(button => {
        button.addEventListener("click", function (e) {
            e.preventDefault();
            const id = this.getAttribute("data-id");
            if (confirm("Are you sure you want to delete this assessment record?")) {
                fetch(`/delete-assessment/${id}`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    }
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        const row = document.getElementById(`assessment-row-${id}`);
                        if (row) {
                            row.classList.add("fade-out");
                            setTimeout(() => row.remove(), 400);
                        } else {
                            location.reload();
                        }
                    } else {
                        alert(data.message || "Failed to delete record.");
                    }
                })
                .catch(err => {
                    console.error("Error deleting assessment:", err);
                    alert("An error occurred. Please try again.");
                });
            }
        });
    });
});
