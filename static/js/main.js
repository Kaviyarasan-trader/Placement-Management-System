/**
 * KSR CDC ERP - Main JavaScript
 * Career Development & Placement Management System
 */

(function() {
    'use strict';

    // ============================================================
    // CSRF Token Setup for AJAX
    // ============================================================
    function getCookie(name) {
        var cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            var cookies = document.cookie.split(';');
            for (var i = 0; i < cookies.length; i++) {
                var cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    var CSRF_TOKEN = window.CSRF_TOKEN || getCookie('csrftoken');

    // ============================================================
    // AJAX Helper
    // ============================================================
    function ajaxRequest(url, method, data, onSuccess, onError) {
        var xhr = new XMLHttpRequest();
        xhr.open(method, url, true);
        xhr.setRequestHeader('X-CSRFToken', CSRF_TOKEN);
        xhr.setRequestHeader('X-Requested-With', 'XMLHttpRequest');

        if (data && !(data instanceof FormData)) {
            xhr.setRequestHeader('Content-Type', 'application/json');
            data = JSON.stringify(data);
        }

        xhr.onload = function() {
            if (xhr.status >= 200 && xhr.status < 300) {
                var response;
                try {
                    response = JSON.parse(xhr.responseText);
                } catch (e) {
                    response = xhr.responseText;
                }
                if (onSuccess) onSuccess(response);
            } else {
                if (onError) onError(xhr);
            }
        };

        xhr.onerror = function() {
            if (onError) onError(xhr);
        };

        xhr.send(data);
    }

    // ============================================================
    // Sidebar Toggle
    // ============================================================
    var sidebar = document.getElementById('sidebar');
    var sidebarToggle = document.getElementById('sidebarToggle');
    var sidebarClose = document.getElementById('sidebarClose');
    var sidebarOverlay = document.getElementById('sidebarOverlay');
    var mainContent = document.getElementById('mainContent');

    function openSidebar() {
        if (sidebar) sidebar.classList.add('show');
        if (sidebarOverlay) sidebarOverlay.classList.add('active');
        document.body.style.overflow = 'hidden';
    }

    function closeSidebar() {
        if (sidebar) sidebar.classList.remove('show');
        if (sidebarOverlay) sidebarOverlay.classList.remove('active');
        document.body.style.overflow = '';
    }

    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', function() {
            if (sidebar && sidebar.classList.contains('show')) {
                closeSidebar();
            } else {
                openSidebar();
            }
        });
    }

    if (sidebarClose) {
        sidebarClose.addEventListener('click', closeSidebar);
    }

    if (sidebarOverlay) {
        sidebarOverlay.addEventListener('click', closeSidebar);
    }

    // Close sidebar on Escape key
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' && sidebar && sidebar.classList.contains('show')) {
            closeSidebar();
        }
    });

    // Responsive sidebar collapse on resize
    var resizeTimer;
    window.addEventListener('resize', function() {
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(function() {
            if (window.innerWidth >= 992) {
                closeSidebar();
                document.body.style.overflow = '';
            }
        }, 150);
    });

    // ============================================================
    // Dark Mode Toggle
    // ============================================================
    var darkModeToggle = document.getElementById('darkModeToggle');
    var darkModeIcon = document.getElementById('darkModeIcon');
    var htmlElement = document.documentElement;

    function setTheme(theme) {
        htmlElement.setAttribute('data-theme', theme);
        localStorage.setItem('theme', theme);
        if (darkModeIcon) {
            if (theme === 'dark') {
                darkModeIcon.classList.remove('fa-moon');
                darkModeIcon.classList.add('fa-sun');
            } else {
                darkModeIcon.classList.remove('fa-sun');
                darkModeIcon.classList.add('fa-moon');
            }
        }
    }

    // Load saved theme
    var savedTheme = localStorage.getItem('theme') || 'light';
    setTheme(savedTheme);

    if (darkModeToggle) {
        darkModeToggle.addEventListener('click', function(e) {
            e.preventDefault();
            var currentTheme = htmlElement.getAttribute('data-theme');
            var newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            setTheme(newTheme);
        });
    }

    // ============================================================
    // Toast Notifications
    // ============================================================
    var toastContainer = document.getElementById('toastContainer');

    function showToast(message, type, duration) {
        type = type || 'info';
        duration = duration || 5000;

        if (!toastContainer) return;

        var toastId = 'toast-' + Date.now();
        var iconMap = {
            success: 'fa-check-circle',
            error: 'fa-exclamation-circle',
            warning: 'fa-exclamation-triangle',
            info: 'fa-info-circle'
        };

        var toastHtml = '<div id="' + toastId + '" class="toast toast-' + type + ' align-items-center border-0" role="alert" aria-live="assertive" aria-atomic="true">' +
            '<div class="d-flex">' +
            '<div class="toast-body">' +
            '<i class="fas ' + (iconMap[type] || iconMap.info) + ' me-2"></i>' +
            message +
            '</div>' +
            '<button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>' +
            '</div>' +
            '</div>';

        toastContainer.insertAdjacentHTML('beforeend', toastHtml);

        var toastElement = document.getElementById(toastId);
        if (toastElement) {
            var bsToast = new bootstrap.Toast(toastElement, { autohide: true, delay: duration });
            bsToast.show();

            toastElement.addEventListener('hidden.bs.toast', function() {
                toastElement.remove();
            });
        }
    }

    // Auto-dismiss Django messages as toasts
    var djangoMessages = document.querySelectorAll('.alert-dismissible');
    djangoMessages.forEach(function(alert) {
        var text = alert.textContent.trim();
        var type = 'info';
        if (alert.classList.contains('alert-success')) type = 'success';
        else if (alert.classList.contains('alert-danger')) type = 'error';
        else if (alert.classList.contains('alert-warning')) type = 'warning';
        else if (alert.classList.contains('alert-info')) type = 'info';

        alert.style.display = 'none';
        showToast(text, type, 6000);
    });

    // Make showToast globally available
    window.showToast = showToast;

    // ============================================================
    // Notification Mark as Read (AJAX)
    // ============================================================
    var notificationList = document.getElementById('notificationList');

    if (notificationList) {
        notificationList.addEventListener('click', function(e) {
            var item = e.target.closest('.notification-item');
            if (item && item.classList.contains('unread')) {
                var notificationId = item.getAttribute('data-notification-id');
                if (notificationId && window.MARK_READ_URL) {
                    ajaxRequest(window.MARK_READ_URL, 'POST', { id: notificationId }, function(response) {
                        item.classList.remove('unread');
                        updateNotificationBadge(-1);
                    });
                }
            }
        });
    }

    // Mark all as read
    document.addEventListener('click', function(e) {
        if (e.target.closest('.mark-all-read')) {
            e.preventDefault();
            if (window.MARK_ALL_READ_URL) {
                ajaxRequest(window.MARK_ALL_READ_URL, 'POST', {}, function(response) {
                    var unreadItems = document.querySelectorAll('.notification-item.unread');
                    unreadItems.forEach(function(item) {
                        item.classList.remove('unread');
                    });
                    var badge = document.querySelector('.notification-badge');
                    if (badge) badge.remove();
                    showToast('All notifications marked as read', 'success');
                });
            }
        }
    });

    function updateNotificationBadge(change) {
        var badge = document.querySelector('.notification-badge');
        if (badge) {
            var count = parseInt(badge.textContent) + change;
            if (count <= 0) {
                badge.remove();
            } else {
                badge.textContent = count;
            }
        }
    }

    // ============================================================
    // Confirm Delete Modal
    // ============================================================
    var confirmDeleteModal = document.getElementById('confirmDeleteModal');
    var confirmDeleteBtn = document.getElementById('confirmDeleteBtn');
    var confirmDeleteMessage = document.getElementById('confirmDeleteMessage');

    document.addEventListener('click', function(e) {
        var deleteBtn = e.target.closest('[data-delete-url]');
        if (deleteBtn) {
            e.preventDefault();
            var url = deleteBtn.getAttribute('data-delete-url');
            var name = deleteBtn.getAttribute('data-delete-name') || 'this item';

            if (confirmDeleteMessage) {
                confirmDeleteMessage.textContent = 'Are you sure you want to delete "' + name + '"? This action cannot be undone.';
            }
            if (confirmDeleteBtn) {
                confirmDeleteBtn.href = url;
            }

            var modal = new bootstrap.Modal(confirmDeleteModal);
            modal.show();
        }
    });

    // ============================================================
    // Form Validation Helpers
    // ============================================================
    var forms = document.querySelectorAll('.needs-validation');
    forms.forEach(function(form) {
        form.addEventListener('submit', function(e) {
            if (!form.checkValidity()) {
                e.preventDefault();
                e.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });

    // Password match validation
    var passwordConfirm = document.getElementById('password_confirm') || document.getElementById('id_password_confirm');
    var passwordInput = document.getElementById('id_new_password1') || document.getElementById('id_password');

    if (passwordConfirm && passwordInput) {
        passwordConfirm.addEventListener('input', function() {
            if (this.value !== passwordInput.value) {
                this.setCustomValidity('Passwords do not match');
            } else {
                this.setCustomValidity('');
            }
        });
    }

    // ============================================================
    // Search Filter Functionality
    // ============================================================
    var searchInputs = document.querySelectorAll('[data-search-table]');
    searchInputs.forEach(function(input) {
        var tableId = input.getAttribute('data-search-table');
        var table = document.getElementById(tableId);
        if (!table) return;

        var rows = table.querySelectorAll('tbody tr');

        input.addEventListener('input', function() {
            var query = this.value.toLowerCase().trim();
            rows.forEach(function(row) {
                var text = row.textContent.toLowerCase();
                if (query === '' || text.indexOf(query) !== -1) {
                    row.style.display = '';
                } else {
                    row.style.display = 'none';
                }
            });
        });
    });

    // ============================================================
    // Sidebar Active State Management
    // ============================================================
    function setActiveSidebarLink() {
        var currentPath = window.location.pathname;
        var navLinks = document.querySelectorAll('.sidebar-nav .nav-link');

        navLinks.forEach(function(link) {
            link.classList.remove('active');
            var href = link.getAttribute('href');
            if (href && currentPath.indexOf(href) === 0 && href !== '/dashboard/') {
                link.classList.add('active');
            } else if (href === '/dashboard/' && currentPath === '/dashboard/') {
                link.classList.add('active');
            }
        });
    }

    setActiveSidebarLink();

    // ============================================================
    // Tooltip Initialization
    // ============================================================
    var tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltipTriggerList.forEach(function(el) {
        new bootstrap.Tooltip(el);
    });

    // ============================================================
    // Table Sort Functionality
    // ============================================================
    document.addEventListener('click', function(e) {
        var sortBtn = e.target.closest('.sort-btn');
        if (!sortBtn) return;

        var table = sortBtn.closest('table');
        if (!table) return;

        var column = parseInt(sortBtn.getAttribute('data-sort-column')) || 0;
        var direction = sortBtn.getAttribute('data-sort-direction') || 'asc';
        var tbody = table.querySelector('tbody');
        if (!tbody) return;

        var rows = Array.from(tbody.querySelectorAll('tr'));

        rows.sort(function(a, b) {
            var aVal = a.cells[column] ? a.cells[column].textContent.trim().toLowerCase() : '';
            var bVal = b.cells[column] ? b.cells[column].textContent.trim().toLowerCase() : '';

            // Try numeric sort
            var aNum = parseFloat(aVal.replace(/[^0-9.-]/g, ''));
            var bNum = parseFloat(bVal.replace(/[^0-9.-]/g, ''));

            if (!isNaN(aNum) && !isNaN(bNum)) {
                return direction === 'asc' ? aNum - bNum : bNum - aNum;
            }

            if (aVal < bVal) return direction === 'asc' ? -1 : 1;
            if (aVal > bVal) return direction === 'asc' ? 1 : -1;
            return 0;
        });

        // Clear existing sort indicators
        table.querySelectorAll('.sort-btn').forEach(function(btn) {
            btn.classList.remove('active');
            var icon = btn.querySelector('i');
            if (icon) {
                icon.classList.remove('fa-sort-up', 'fa-sort-down');
                icon.classList.add('fa-sort');
            }
        });

        // Update sort direction
        var newDirection = direction === 'asc' ? 'desc' : 'asc';
        sortBtn.setAttribute('data-sort-direction', newDirection);
        sortBtn.classList.add('active');

        var sortIcon = sortBtn.querySelector('i');
        if (sortIcon) {
            sortIcon.classList.remove('fa-sort', 'fa-sort-up', 'fa-sort-down');
            sortIcon.classList.add(newDirection === 'asc' ? 'fa-sort-up' : 'fa-sort-down');
        }

        // Reorder rows
        rows.forEach(function(row) {
            tbody.appendChild(row);
        });
    });

    // ============================================================
    // Print Page Function
    // ============================================================
    window.printPage = function() {
        window.print();
    };

    window.printSection = function(sectionId) {
        var section = document.getElementById(sectionId);
        if (!section) return;

        var printWindow = window.open('', '_blank');
        printWindow.document.write('<!DOCTYPE html><html><head><title>Print - KSR CDC ERP</title>');
        printWindow.document.write('<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">');
        printWindow.document.write('<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">');
        printWindow.document.write('<style>body{font-family:Inter,sans-serif;padding:20px;font-size:12px;}');
        printWindow.document.write('table{width:100%;border-collapse:collapse;}');
        printWindow.document.write('th,td{border:1px solid #ddd;padding:8px;text-align:left;}');
        printWindow.document.write('th{background:#f5f5f5;font-weight:600;}</style>');
        printWindow.document.write('</head><body>');
        printWindow.document.write('<h4 style="text-align:center;margin-bottom:20px;">KSR Career Development & Placement Cell</h4>');
        printWindow.document.write(section.innerHTML);
        printWindow.document.write('<script>window.onload=function(){window.print();window.close();}<\/script>');
        printWindow.document.write('</body></html>');
        printWindow.document.close();
    };

    // ============================================================
    // Loading Spinner
    // ============================================================
    var loadingOverlay = document.getElementById('loadingOverlay');

    window.showLoading = function() {
        if (loadingOverlay) loadingOverlay.style.display = 'flex';
    };

    window.hideLoading = function() {
        if (loadingOverlay) loadingOverlay.style.display = 'none';
    };

    // Show loading on form submit
    document.addEventListener('submit', function(e) {
        var form = e.target;
        if (form.classList.contains('show-loading') || form.hasAttribute('data-show-loading')) {
            showLoading();
        }
    });

    // ============================================================
    // Chart.js Defaults
    // ============================================================
    if (typeof Chart !== 'undefined') {
        Chart.defaults.font.family = "'Inter', sans-serif";
        Chart.defaults.font.size = 12;
        Chart.defaults.plugins.legend.labels.usePointStyle = true;
        Chart.defaults.plugins.legend.labels.padding = 16;
        Chart.defaults.plugins.tooltip.backgroundColor = 'rgba(26, 32, 44, 0.9)';
        Chart.defaults.plugins.tooltip.titleFont = { weight: '600', size: 13 };
        Chart.defaults.plugins.tooltip.bodyFont = { size: 12 };
        Chart.defaults.plugins.tooltip.padding = 12;
        Chart.defaults.plugins.tooltip.cornerRadius = 8;
        Chart.defaults.plugins.tooltip.displayColors = true;
        Chart.defaults.plugins.tooltip.boxPadding = 4;
        Chart.defaults.responsive = true;
        Chart.defaults.maintainAspectRatio = false;
    }

    // ============================================================
    // Date Formatting Helper
    // ============================================================
    window.formatDate = function(dateStr, format) {
        var date = new Date(dateStr);
        if (isNaN(date.getTime())) return dateStr;

        format = format || 'DD/MM/YYYY';
        var day = String(date.getDate()).padStart(2, '0');
        var month = String(date.getMonth() + 1).padStart(2, '0');
        var year = date.getFullYear();
        var hours = String(date.getHours()).padStart(2, '0');
        var minutes = String(date.getMinutes()).padStart(2, '0');

        var months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                       'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
        var monthName = months[date.getMonth()];

        switch (format) {
            case 'DD/MM/YYYY': return day + '/' + month + '/' + year;
            case 'MM/DD/YYYY': return month + '/' + day + '/' + year;
            case 'YYYY-MM-DD': return year + '-' + month + '-' + day;
            case 'DD MMM YYYY': return day + ' ' + monthName + ' ' + year;
            case 'DD MMM YYYY, HH:mm': return day + ' ' + monthName + ' ' + year + ', ' + hours + ':' + minutes;
            default: return day + '/' + month + '/' + year;
        }
    };

    // ============================================================
    // Number Formatting Helper
    // ============================================================
    window.formatNumber = function(num) {
        if (num === null || num === undefined) return '0';
        return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    };

    window.formatCurrency = function(amount, currency) {
        currency = currency || 'INR';
        var formatted = formatNumber(amount);
        return currency === 'INR' ? '\u20B9' + formatted : currency + ' ' + formatted;
    };

    // ============================================================
    // Copy to Clipboard
    // ============================================================
    window.copyToClipboard = function(text) {
        if (navigator.clipboard) {
            navigator.clipboard.writeText(text).then(function() {
                showToast('Copied to clipboard', 'success', 2000);
            });
        } else {
            var textArea = document.createElement('textarea');
            textArea.value = text;
            textArea.style.position = 'fixed';
            textArea.style.left = '-9999px';
            document.body.appendChild(textArea);
            textArea.select();
            try {
                document.execCommand('copy');
                showToast('Copied to clipboard', 'success', 2000);
            } catch (err) {
                showToast('Failed to copy', 'error', 2000);
            }
            document.body.removeChild(textArea);
        }
    };

    // ============================================================
    // Auto-Resize Textareas
    // ============================================================
    document.addEventListener('input', function(e) {
        if (e.target.tagName === 'TEXTAREA' && e.target.hasAttribute('data-auto-resize')) {
            e.target.style.height = 'auto';
            e.target.style.height = e.target.scrollHeight + 'px';
        }
    });

    // ============================================================
    // Confirm Action Helper
    // ============================================================
    window.confirmAction = function(message, callback) {
        if (confirm(message)) {
            callback();
        }
    };

    // ============================================================
    // Debounce Helper
    // ============================================================
    window.debounce = function(func, wait) {
        var timeout;
        return function() {
            var context = this, args = arguments;
            clearTimeout(timeout);
            timeout = setTimeout(function() {
                func.apply(context, args);
            }, wait);
        };
    };

    // ============================================================
    // Initialize on DOM Ready
    // ============================================================
    document.addEventListener('DOMContentLoaded', function() {
        // Animate elements with animation classes
        var animateElements = document.querySelectorAll('.animate-fade-in, .animate-fade-in-up');
        animateElements.forEach(function(el) {
            el.style.opacity = '0';
            setTimeout(function() {
                el.style.opacity = '';
            }, 100);
        });
    });

})();
