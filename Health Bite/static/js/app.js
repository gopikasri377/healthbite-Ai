// Toast alert manager
function showToast(message, type = 'success') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `alert-toast ${type}`;
    toast.innerHTML = `<span class="toast-message">${message}</span>`;
    toast.style.cursor = 'pointer';
    toast.title = 'Click to dismiss';
    
    container.appendChild(toast);
    
    // Trigger slide-in transition
    setTimeout(() => toast.classList.add('show'), 10);
    
    // Auto-dismiss after 3.5 seconds
    const timer = setTimeout(() => dismissToast(toast), 3500);
    
    // Click to dismiss early
    toast.addEventListener('click', () => {
        clearTimeout(timer);
        dismissToast(toast);
    });
}

function dismissToast(toast) {
    toast.classList.remove('show');
    setTimeout(() => toast.remove(), 300);
}

// Interactive Star Ratings
document.addEventListener('DOMContentLoaded', () => {

    // Auto-dismiss server-side flashed toasts that load with .show class
    document.querySelectorAll('.alert-toast.show').forEach(toast => {
        toast.style.cursor = 'pointer';
        toast.title = 'Click to dismiss';
        const timer = setTimeout(() => dismissToast(toast), 3500);
        toast.addEventListener('click', () => { clearTimeout(timer); dismissToast(toast); });
    });

    const stars = document.querySelectorAll('.rating-widget .star');
    const ratingInput = document.getElementById('rating-value');
    
    if (stars.length > 0 && ratingInput) {
        stars.forEach(star => {
            star.addEventListener('click', () => {
                const value = parseInt(star.getAttribute('data-value'));
                ratingInput.value = value;
                
                // Highlight active stars
                stars.forEach(s => {
                    const sVal = parseInt(s.getAttribute('data-value'));
                    if (sVal <= value) {
                        s.classList.add('selected');
                    } else {
                        s.classList.remove('selected');
                    }
                });
            });

            star.addEventListener('mouseover', () => {
                const value = parseInt(star.getAttribute('data-value'));
                stars.forEach(s => {
                    const sVal = parseInt(s.getAttribute('data-value'));
                    if (sVal <= value) {
                        s.classList.add('selected');
                    } else {
                        s.classList.remove('selected');
                    }
                });
            });

            star.addEventListener('mouseout', () => {
                const currentVal = parseInt(ratingInput.value) || 0;
                stars.forEach(s => {
                    const sVal = parseInt(s.getAttribute('data-value'));
                    if (sVal <= currentVal) {
                        s.classList.add('selected');
                    } else {
                        s.classList.remove('selected');
                    }
                });
            });
        });
    }

    // Category Filter & Search Logic
    const searchInput = document.getElementById('food-search');
    const categoryChips = document.querySelectorAll('.category-chip');
    const foodCards = document.querySelectorAll('.food-card');

    function filterFoods() {
        const query = searchInput ? searchInput.value.toLowerCase().trim() : '';
        const activeChip = document.querySelector('.category-chip.active');
        const activeCategory = activeChip ? activeChip.getAttribute('data-category') : 'All';

        foodCards.forEach(card => {
            const name = card.querySelector('.food-name').textContent.toLowerCase();
            const restaurant = card.querySelector('.food-restaurant').textContent.toLowerCase();
            const category = card.getAttribute('data-category');
            
            const matchesSearch = name.includes(query) || restaurant.includes(query);
            const matchesCategory = activeCategory === 'All' || category === activeCategory;

            if (matchesSearch && matchesCategory) {
                card.style.display = 'flex';
            } else {
                card.style.display = 'none';
            }
        });
    }

    if (searchInput) {
        searchInput.addEventListener('input', filterFoods);
    }

    if (categoryChips.length > 0) {
        categoryChips.forEach(chip => {
            chip.addEventListener('click', () => {
                categoryChips.forEach(c => c.classList.remove('active'));
                chip.classList.add('active');
                filterFoods();
            });
        });
    }

    // BMI Calculator Logic
    const weightInput = document.getElementById('weight');
    const heightInput = document.getElementById('height');
    const bmiValDisplay = document.getElementById('bmi-value');
    const bmiCatDisplay = document.getElementById('bmi-category');
    const bmiPointer = document.getElementById('bmi-pointer');
    const bmiHidden = document.getElementById('bmi-hidden');

    function calculateBMI() {
        if (!weightInput || !heightInput) return;
        const weight = parseFloat(weightInput.value);
        const height = parseFloat(heightInput.value);

        if (weight > 0 && height > 0) {
            const heightInMeters = height / 100;
            const bmi = weight / (heightInMeters * heightInMeters);
            const bmiFixed = bmi.toFixed(1);

            if (bmiValDisplay) bmiValDisplay.textContent = bmiFixed;
            if (bmiHidden) bmiHidden.value = bmiFixed;

            // Classify BMI
            let category = 'Normal';
            let categoryClass = 'normal';
            if (bmi < 18.5) {
                category = 'Underweight';
                categoryClass = 'underweight';
            } else if (bmi >= 25.0) {
                category = 'Overweight';
                categoryClass = 'overweight';
            }

            if (bmiCatDisplay) {
                bmiCatDisplay.textContent = category;
                bmiCatDisplay.className = `bmi-category ${categoryClass}`;
            }

            // Gauge Pointer position (Map BMI range 15 to 35)
            const minBmi = 15;
            const maxBmi = 35;
            let percent = ((bmi - minBmi) / (maxBmi - minBmi)) * 100;
            if (percent < 0) percent = 0;
            if (percent > 100) percent = 100;

            if (bmiPointer) {
                bmiPointer.style.left = `${percent}%`;
            }
        }
    }

    if (weightInput && heightInput) {
        weightInput.addEventListener('input', calculateBMI);
        heightInput.addEventListener('input', calculateBMI);
        // Initial run on page load
        calculateBMI();
    }

    // Goal Cards Selection
    const goalCards = document.querySelectorAll('.goal-card');
    const goalInput = document.getElementById('goal-hidden');

    if (goalCards.length > 0 && goalInput) {
        goalCards.forEach(card => {
            card.addEventListener('click', () => {
                goalCards.forEach(c => c.classList.remove('active'));
                card.classList.add('active');
                goalInput.value = card.getAttribute('data-goal');
            });
        });
    }

    // Ajax Cart actions
    const addToCartButtons = document.querySelectorAll('.add-cart-btn');
    if (addToCartButtons.length > 0) {
        addToCartButtons.forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.preventDefault();
                const foodId = btn.getAttribute('data-food-id');
                
                fetch('/cart/add', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ food_id: foodId, quantity: 1 })
                })
                .then(res => res.json())
                .then(data => {
                    if (data.success) {
                        showToast(data.message, 'success');
                        // Update cart count bubbles
                        const bubbles = document.querySelectorAll('.cart-badge');
                        bubbles.forEach(b => {
                            b.textContent = data.cart_count;
                            b.style.display = 'block';
                        });
                    } else {
                        showToast(data.message || 'Please log in to add items.', 'error');
                        if (data.redirect) {
                            setTimeout(() => {
                                window.location.href = data.redirect;
                            }, 1000);
                        }
                    }
                })
                .catch(err => {
                    console.error(err);
                    showToast('An error occurred. Please try again.', 'error');
                });
            });
        });
    }

    // Cart Quantity management & removal
    window.updateCartQty = function(cartId, change) {
        const qtyDisplay = document.getElementById(`qty-${cartId}`);
        if (!qtyDisplay) return;

        let currentQty = parseInt(qtyDisplay.textContent);
        let newQty = currentQty + change;
        
        if (newQty < 1) {
            window.removeCartItem(cartId);
            return;
        }

        fetch('/cart/update', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ cart_id: cartId, quantity: newQty })
        })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                qtyDisplay.textContent = newQty;
                // Update item subtotal
                const subtotalDisplay = document.getElementById(`subtotal-${cartId}`);
                if (subtotalDisplay) subtotalDisplay.textContent = `$${data.item_total.toFixed(2)}`;
                
                // Update cart Summary prices
                updateSummaryDOM(data);
                showToast('Cart updated!', 'success');
            } else {
                showToast(data.message, 'error');
            }
        })
        .catch(err => {
            console.error(err);
            showToast('Failed to update cart.', 'error');
        });
    };

    window.removeCartItem = function(cartId) {
        if (!confirm('Are you sure you want to remove this item?')) return;

        fetch('/cart/remove', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ cart_id: cartId })
        })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                const itemRow = document.getElementById(`cart-row-${cartId}`);
                if (itemRow) itemRow.remove();
                
                // Update cart Summary prices or show empty state
                updateSummaryDOM(data);
                showToast('Item removed from cart!', 'success');

                // If cart is empty, reload page to render empty state
                if (data.cart_count === 0) {
                    window.location.reload();
                }
            } else {
                showToast(data.message, 'error');
            }
        })
        .catch(err => {
            console.error(err);
            showToast('Failed to remove item.', 'error');
        });
    };

    function updateSummaryDOM(data) {
        const subtotalSum = document.getElementById('summary-subtotal');
        const totalSum = document.getElementById('summary-total');
        const bubbles = document.querySelectorAll('.cart-badge');

        if (subtotalSum) subtotalSum.textContent = `$${data.cart_total.toFixed(2)}`;
        if (totalSum) totalSum.textContent = `$${(data.cart_total + 5.0).toFixed(2)}`; // Including mock delivery $5.00
        
        bubbles.forEach(b => {
            b.textContent = data.cart_count;
            if (data.cart_count === 0) {
                b.style.display = 'none';
            } else {
                b.style.display = 'block';
            }
        });
    }

    // Payment Process Loader Simulation
    const paymentForm = document.getElementById('mock-payment-form');
    if (paymentForm) {
        paymentForm.addEventListener('submit', (e) => {
            const options = document.querySelector('.payment-options-grid');
            const loader = document.querySelector('.payment-loader');
            if (options && loader) {
                options.style.display = 'none';
                loader.style.display = 'flex';
            }
        });
    }

    // Real-Time Delivery Tracking Simulator (Polling/Increment status)
    const activeTrackingSection = document.getElementById('active-order-tracking');
    if (activeTrackingSection) {
        const orderId = activeTrackingSection.getAttribute('data-order-id');
        const currentStatus = activeTrackingSection.getAttribute('data-status');
        
        if (orderId && currentStatus !== 'Delivered') {
            // Set up a periodic check every 7 seconds to simulate order movement
            const statusSteps = ['Pending', 'Accepted', 'Preparing', 'Ready', 'Out for Delivery', 'Delivered'];
            
            const trackingInterval = setInterval(() => {
                fetch(`/order/simulate_step/${orderId}`)
                .then(res => res.json())
                .then(data => {
                    if (data.success) {
                        const status = data.status;
                        // Update stepper UI
                        updateStepperUI(status);
                        
                        // Show toast of updated state
                        showToast(`Order status updated to: ${status}`, 'success');
                        
                        if (status === 'Delivered') {
                            clearInterval(trackingInterval);
                            setTimeout(() => {
                                window.location.reload(); // Refresh to render the feedback review form
                            }, 2000);
                        }
                    }
                })
                .catch(err => console.error('Error tracking status:', err));
            }, 7000);
        }
    }

    function updateStepperUI(status) {
        const steps = ['Pending', 'Accepted', 'Preparing', 'Ready', 'Out for Delivery', 'Delivered'];
        const currentIdx = steps.indexOf(status);
        
        const stepperNodes = document.querySelectorAll('.tracking-stepper .stepper-step');
        stepperNodes.forEach((node, idx) => {
            node.classList.remove('active', 'completed');
            if (idx < currentIdx) {
                node.classList.add('completed');
            } else if (idx === currentIdx) {
                node.classList.add('active');
            }
        });

        // Update top summary text
        const statusSummary = document.getElementById('tracking-summary-status');
        if (statusSummary) {
            statusSummary.textContent = status;
        }

        // Update estimated delivery time
        const estTime = document.getElementById('est-delivery-time');
        if (estTime) {
            if (status === 'Delivered') {
                estTime.textContent = 'Delivered!';
            } else {
                const minutesLeft = Math.max(5, (5 - currentIdx) * 7);
                estTime.textContent = `Arriving in ${minutesLeft} mins`;
            }
        }
    }
});
