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
        theme = theme === 'dark' ? 'dark' : 'light';
        htmlElement.setAttribute('data-theme', theme);
        htmlElement.setAttribute('data-bs-theme', theme);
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

        var toastHtml = '<div id="' + toastId + '" class="toast toast-' + type + '" role="alert" aria-live="assertive" aria-atomic="true">' +
            '<div class="d-flex align-items-center">' +
            '<div class="toast-body flex-grow-1">' +
            '<span class="toast-icon"><i class="fas ' + (iconMap[type] || iconMap.info) + '"></i></span>' +
            '<span>' + message + '</span>' +
            '</div>' +
            '<button type="button" class="btn-close me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>' +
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
    // App Dialog (custom alert / confirm modal)
    // ============================================================
    var appModalEl = document.getElementById('appModal');
    var appModalInstance = null;
    var appModalResolve = null;
    var appModalWired = false;

    var appModalTypes = {
        success: { icon: 'fa-check-circle',         cls: 'icon-success', title: 'Success',         btn: 'btn-success' },
        error:   { icon: 'fa-exclamation-circle',   cls: 'icon-danger',  title: 'Error',           btn: 'btn-danger' },
        danger:  { icon: 'fa-exclamation-triangle', cls: 'icon-danger',  title: 'Confirm Action',  btn: 'btn-danger' },
        warning: { icon: 'fa-exclamation-triangle', cls: 'icon-warning', title: 'Please Confirm',  btn: 'btn-danger' },
        info:    { icon: 'fa-info-circle',          cls: 'icon-info',    title: 'Information',     btn: 'btn-primary' }
    };

    function getAppModal() {
        if (!appModalInstance && appModalEl) {
            appModalInstance = new bootstrap.Modal(appModalEl);
        }
        return appModalInstance;
    }

    function settleAppModal(result) {
        if (appModalResolve) {
            var resolve = appModalResolve;
            appModalResolve = null;
            resolve(result);
        }
    }

    function showAppModal(options) {
        options = options || {};
        var isConfirm = options.mode === 'confirm';
        var type = appModalTypes[options.type] ? options.type : 'info';
        var cfg = appModalTypes[type];

        return new Promise(function(resolve) {
            if (!appModalEl || typeof bootstrap === 'undefined' || !bootstrap.Modal) {
                resolve(isConfirm ? false : undefined);
                return;
            }

            appModalResolve = resolve;

            var iconEl = document.getElementById('appModalIcon');
            if (iconEl) {
                iconEl.className = 'app-modal-icon ' + cfg.cls;
                var icon = iconEl.querySelector('i');
                if (icon) icon.className = 'fas ' + cfg.icon;
            }

            var titleEl = document.getElementById('appModalTitle');
            if (titleEl) titleEl.textContent = options.title || cfg.title;

            var msgEl = document.getElementById('appModalMessage');
            if (msgEl) msgEl.textContent = options.message || '';

            var cancelBtn = document.getElementById('appModalCancel');
            if (cancelBtn) {
                cancelBtn.style.display = isConfirm ? '' : 'none';
                cancelBtn.textContent = options.cancelText || 'Cancel';
            }

            var confirmBtn = document.getElementById('appModalConfirm');
            if (confirmBtn) {
                confirmBtn.textContent = options.confirmText || (isConfirm ? 'Confirm' : 'OK');
                confirmBtn.className = 'btn px-4 ' + cfg.btn;
            }

            var modal = getAppModal();
            if (modal) modal.show();
        });
    }

    function wireAppModal() {
        if (appModalWired || !appModalEl) return;
        appModalWired = true;

        document.getElementById('appModalConfirm').addEventListener('click', function() {
            settleAppModal(true);
            var modal = getAppModal();
            if (modal) modal.hide();
        });

        document.getElementById('appModalCancel').addEventListener('click', function() {
            settleAppModal(false);
            var modal = getAppModal();
            if (modal) modal.hide();
        });

        // Backdrop click / Escape resolves as cancel
        appModalEl.addEventListener('hidden.bs.modal', function() {
            settleAppModal(false);
        });
    }

    window.AppUI = {
        alert: function(message, type, title) {
            wireAppModal();
            return showAppModal({ mode: 'alert', message: message, type: type || 'info', title: title });
        },
        confirm: function(message, options) {
            wireAppModal();
            options = options || {};
            options.mode = 'confirm';
            options.message = message;
            return showAppModal(options);
        }
    };

    // Intercept clicks on elements marked with data-confirm.
    // On confirm, the attribute is removed and the click is re-dispatched
    // so the original navigation / form submission proceeds normally.
    document.addEventListener('click', function(e) {
        var el = e.target.closest('[data-confirm]');
        if (!el || el.tagName === 'FORM') return;
        if (el.closest('#appModal') || el.closest('#confirmDeleteModal')) return;

        e.preventDefault();
        e.stopPropagation();

        AppUI.confirm(el.getAttribute('data-confirm'), {
            type: el.getAttribute('data-confirm-type') || 'warning',
            title: el.getAttribute('data-confirm-title') || '',
            confirmText: el.getAttribute('data-confirm-button') || 'Confirm',
            cancelText: 'Cancel'
        }).then(function(confirmed) {
            if (!confirmed) return;
            el.removeAttribute('data-confirm');
            el.click();
        });
    });

    // Intercept form submissions marked with data-confirm (e.g. logout).
    document.addEventListener('submit', function(e) {
        var form = e.target;
        if (!(form instanceof HTMLFormElement)) return;
        if (!form.hasAttribute('data-confirm') || form.dataset.confirmPassed) return;

        e.preventDefault();
        e.stopPropagation();

        AppUI.confirm(form.getAttribute('data-confirm'), {
            type: form.getAttribute('data-confirm-type') || 'warning',
            title: form.getAttribute('data-confirm-title') || '',
            confirmText: form.getAttribute('data-confirm-button') || 'Confirm',
            cancelText: 'Cancel'
        }).then(function(confirmed) {
            if (!confirmed) return;
            form.dataset.confirmPassed = '1';
            if (typeof form.requestSubmit === 'function') {
                form.requestSubmit();
            } else {
                form.submit();
            }
        });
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
        AppUI.confirm(message, { type: 'warning' }).then(function(confirmed) {
            if (confirmed) {
                callback();
            }
        });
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
    // Mobile Responsive Enhancements
    // ============================================================
    function wrapTablesForMobile() {
        var tables = document.querySelectorAll('table.table, table');
        tables.forEach(function(table) {
            if (table.closest('.table-responsive') || table.closest('.table-mobile-cards-wrap')) return;
            var wrap = document.createElement('div');
            wrap.className = 'table-responsive';
            table.parentNode.insertBefore(wrap, table);
            wrap.appendChild(table);
        });
    }

    function initMobileTableCards() {
        wrapTablesForMobile();
        var tables = document.querySelectorAll('.table-responsive table, .table-container table, .card-body > table, .card > table, table.table');
        tables.forEach(function(table) {
            if (table.classList.contains('table-no-cards') || table.classList.contains('table-mobile-cards')) return;
            var headers = [];
            var ths = table.querySelectorAll('thead th');
            ths.forEach(function(th) { headers.push((th.textContent || '').trim().replace(/\s+/g, ' ')); });
            if (!headers.length) return;
            // Keep extremely wide tables as scroll containers; convert others to mobile cards.
            if (headers.length > 12 || table.hasAttribute('data-mobile-scroll') || table.classList.contains('table-mobile-scroll')) {
                table.classList.add('table-mobile-scroll');
                var resp = table.closest('.table-responsive');
                if (resp) resp.classList.add('table-scroll-wrap');
                return;
            }
            var rows = table.querySelectorAll('tbody tr');
            rows.forEach(function(row) {
                var cells = row.querySelectorAll('td');
                if (cells.length === 1 && cells[0].hasAttribute('colspan')) return;
                cells.forEach(function(td, idx) {
                    if (!td.getAttribute('data-label')) {
                        var label = headers[idx] || '';
                        if (label.length > 40) label = label.substring(0, 40);
                        td.setAttribute('data-label', label);
                    }
                });
            });
            table.classList.add('table-mobile-cards');
        });
    }

    function initMobileSidebarBehavior() {
        // Close sidebar when a nav link is clicked on mobile
        document.querySelectorAll('.sidebar-nav .nav-link').forEach(function(link) {
            link.addEventListener('click', function() {
                if (window.innerWidth < 992) closeSidebar();
            });
        });

        // Ensure body scroll is restored when sidebar not visible
        if (window.innerWidth >= 992) {
            document.body.style.overflow = '';
        }
    }

    function initResponsiveCharts() {
        if (typeof Chart === 'undefined') return;
        function applyChartResponsiveness() {
            var mobile = window.innerWidth < 768;
            if (Chart.instances) {
                Object.keys(Chart.instances).forEach(function(key) {
                    var ch = Chart.instances[key];
                    if (!ch) return;
                    if (mobile) {
                        ch.options.responsive = true;
                        ch.options.maintainAspectRatio = false;
                    }
                    if (ch.resize) ch.resize();
                    if (mobile && ch.update) ch.update('none');
                });
            }
        }
        // initial and on resize
        setTimeout(applyChartResponsiveness, 50);
        var resizeTimer2;
        window.addEventListener('resize', function() {
            clearTimeout(resizeTimer2);
            resizeTimer2 = setTimeout(function() { applyChartResponsiveness(); }, 150);
        });
    }

    // ============================================================
    // Page Enhancements (run on load and after SPA swap)
    // ============================================================
    function initPageEnhancements(root) {
        root = root || document;
        var animateElements = root.querySelectorAll('.animate-fade-in, .animate-fade-in-up');
        animateElements.forEach(function(el) {
            el.style.opacity = '0';
            setTimeout(function() { el.style.opacity = ''; }, 100);
        });
        initMobileTableCards();
        initResponsiveCharts();
        initAutoSubmitForms(root);
        initSpaLinks(root);
    }

    function initAutoSubmitForms(root) {
        root = root || document;
        // Auto-submit selects on change (intentional user action)
        root.querySelectorAll('form[method="get"] select').forEach(function(sel) {
            if (sel.dataset.spaBound) return;
            sel.dataset.spaBound = '1';
            sel.addEventListener('change', function() {
                var form = this.closest('form');
                if (form && typeof form.requestSubmit === 'function') form.requestSubmit();
                else if (form) form.submit();
            });
        });
        // Do NOT auto-submit text/search inputs while typing.
        // Typing, pausing, and continuing must never trigger refresh or focus loss.
        // Users submit via Enter or an explicit search/filter button.
    }

    function executeInlineScripts(container) {
        var scripts = container.querySelectorAll('script');
        scripts.forEach(function(oldScript) {
            var type = (oldScript.getAttribute('type') || '').trim().toLowerCase();
            if (type && type !== 'text/javascript' && type !== 'application/javascript') return;
            if (oldScript.src) return; // avoid reloading external scripts unexpectedly
            var s = document.createElement('script');
            s.text = oldScript.textContent;
            oldScript.parentNode.replaceChild(s, oldScript);
        });
    }

    function updateActiveNav(path) {
        var links = document.querySelectorAll('.sidebar-nav .nav-link[href]');
        var best = null, bestLen = -1;
        links.forEach(function(link) {
            link.classList.remove('active');
            var href = link.getAttribute('href') || '';
            try { href = new URL(href, window.location.origin).pathname; } catch(e) { return; }
            if (!href.startsWith('/')) return;
            // Exact or prefix match, prefer longest match. Treat /dashboard/ as exact for dashboard.
            var match = false;
            if (href === '/') { match = path === '/'; }
            else { match = path === href || path.startsWith(href); }
            if (match && href.length > bestLen) { best = link; bestLen = href.length; }
        });
        if (best) best.classList.add('active');
    }

    function showSpaLoading() {
        var el = document.getElementById('spaLoadingBar');
        if (!el) {
            el = document.createElement('div');
            el.id = 'spaLoadingBar';
            el.style.cssText = 'position:fixed;top:0;left:0;height:3px;width:0;background:linear-gradient(90deg,#2980b9,#27ae60);z-index:99999;transition:width .2s ease,opacity .2s ease;opacity:1;';
            document.body.appendChild(el);
        }
        el.style.opacity = '1'; el.style.width = '30%';
        setTimeout(function(){ if(el.style.width==='30%') el.style.width='70%'; }, 200);
    }
    function hideSpaLoading() {
        var el = document.getElementById('spaLoadingBar');
        if (!el) return;
        el.style.width = '100%';
        setTimeout(function(){ el.style.opacity='0'; el.style.width='0'; }, 250);
    }

    function shouldSpaNavigate(a, e) {
        if (!a) return false;
        if (e && (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey)) return false;
        if (a.hasAttribute('download') || a.dataset.noSpa !== undefined) return false;
        var target = (a.getAttribute('target') || '').toLowerCase();
        if (target && target !== '_self') return false;
        var href = a.getAttribute('href') || '';
        if (!href || href.startsWith('#') || href.startsWith('javascript:') || href.startsWith('mailto:') || href.startsWith('tel:')) return false;
        var url;
        try { url = new URL(href, window.location.origin); } catch(e) { return false; }
        if (url.origin !== window.location.origin) return false;
        if (url.pathname.startsWith('/media/') || url.pathname.startsWith('/static/') || url.pathname.startsWith('/admin/')) return false;
        // Allow normal navigation for logout/form-post-only style links? logout is a form; links are fine.
        return true;
    }

    async function spaNavigate(url, push, force) {
        var current = window.location.pathname + window.location.search;
        var next = url.pathname + url.search;
        if (!force && next === current) {
            if (url.hash) window.location.hash = url.hash;
            return;
        }
        showSpaLoading();
        try {
            var res = await fetch(url.href, {
                headers: { 'X-Requested-With': 'XMLHttpRequest', 'X-SPA': '1' },
                credentials: 'same-origin'
            });
            if (!res.ok) { window.location.href = url.href; return; }
            var ct = (res.headers.get('content-type') || '').toLowerCase();
            if (ct.indexOf('text/html') === -1) { window.location.href = url.href; return; }
            var html = await res.text();
            var parser = new DOMParser();
            var doc = parser.parseFromString(html, 'text/html');
            var newContent = doc.querySelector('#contentWrapper');
            var curContent = document.querySelector('#contentWrapper');
            if (!newContent || !curContent) { window.location.href = url.href; return; }

            // Update title
            var title = doc.querySelector('title');
            if (title) document.title = title.textContent;

            // Update breadcrumb
            var newBc = doc.querySelector('#topBreadcrumb');
            var curBc = document.querySelector('#topBreadcrumb');
            if (newBc && curBc) curBc.innerHTML = newBc.innerHTML;

            // Capture focused form field (to restore after swap)
            var active = document.activeElement;
            var focusInfo = null;
            if (active && curContent.contains(active) && (active.tagName === 'INPUT' || active.tagName === 'TEXTAREA' || active.tagName === 'SELECT')) {
                focusInfo = {
                    name: active.getAttribute('name'),
                    id: active.id,
                    tag: active.tagName,
                    type: active.getAttribute('type'),
                    value: active.value,
                    start: active.selectionStart,
                    end: active.selectionEnd
                };
            }

            // Cleanup old chart instances for canvases being removed
            if (typeof Chart !== 'undefined' && Chart.instances) {
                Object.keys(Chart.instances).forEach(function(key) {
                    var ch = Chart.instances[key];
                    if (ch && ch.canvas && (curContent.contains(ch.canvas) || (document.querySelector('#spaExtraJs') && document.querySelector('#spaExtraJs').contains(ch.canvas)))) {
                        try { ch.destroy(); } catch(e) {}
                    }
                });
            }

            // Swap content
            curContent.innerHTML = newContent.innerHTML;
            executeInlineScripts(curContent);

            // Swap extra_js scripts
            var newExtra = doc.querySelector('#spaExtraJs');
            var curExtra = document.querySelector('#spaExtraJs');
            if (newExtra && curExtra) {
                curExtra.innerHTML = newExtra.innerHTML;
                executeInlineScripts(curExtra);
            }

            // Update nav active state
            var finalPath = new URL(res.url).pathname;
            updateActiveNav(finalPath);

            // Close mobile sidebar
            if (window.innerWidth < 992) closeSidebar();

            // Scroll to top of content
            window.scrollTo({ top: 0, behavior: 'instant' });

            if (push !== false) {
                history.pushState({ spa: true, url: res.url }, '', res.url);
            }
            initPageEnhancements(curContent);

            // Restore focus for search/filter inputs after SPA swap
            if (focusInfo) {
                var selector = null;
                if (focusInfo.id) selector = '#' + CSS.escape(focusInfo.id);
                else if (focusInfo.name) selector = (focusInfo.tag.toLowerCase()) + '[name="' + CSS.escape(focusInfo.name) + '"]';
                var nextField = selector ? curContent.querySelector(selector) : null;
                if (nextField) {
                    nextField.focus({ preventScroll: true });
                    if (typeof focusInfo.start === 'number' && nextField.setSelectionRange) {
                        var val = nextField.value || '';
                        var s = Math.min(focusInfo.start, val.length);
                        var epos = Math.min(focusInfo.end, val.length);
                        try { nextField.setSelectionRange(s, epos); } catch(e) {}
                    }
                }
            }
        } catch (err) {
            console.error('SPA navigation failed', err);
            window.location.href = url.href;
        } finally {
            hideSpaLoading();
        }
    }

    function initSpaLinks(root) {
        root = root || document;
        root.querySelectorAll('a[href]').forEach(function(a) {
            if (a.dataset.spaBound) return;
            a.dataset.spaBound = '1';
            a.addEventListener('click', function(e) {
                if (!shouldSpaNavigate(this, e)) return;
                e.preventDefault();
                spaNavigate(new URL(this.href, window.location.origin), true);
            });
        });
        // Intercept GET forms for SPA-like behavior
        root.querySelectorAll('form[method="get"], form:not([method])').forEach(function(form) {
            if (form.dataset.spaBound) return;
            var method = (form.getAttribute('method') || 'get').toLowerCase();
            if (method !== 'get') return;
            form.dataset.spaBound = '1';
            form.addEventListener('submit', function(e) {
                if (e.defaultPrevented) return;
                if (form.dataset.noSpa !== undefined || form.target && form.target !== '_self') return;
                var action = form.getAttribute('action') || window.location.href;
                var url;
                try { url = new URL(action, window.location.origin); } catch(err) { return; }
                if (url.origin !== window.location.origin) return;
                if (url.pathname.startsWith('/media/') || url.pathname.startsWith('/static/') || url.pathname.startsWith('/admin/')) return;
                e.preventDefault();
                var fd = new FormData(form);
                var params = new URLSearchParams();
                fd.forEach(function(v, k) { if (v !== '') params.append(k, v); });
                url.search = params.toString();
                spaNavigate(url, true);
            });
        });
    }

    window.addEventListener('popstate', function(e) {
        var url = new URL((e.state && e.state.url) ? e.state.url : window.location.href);
        spaNavigate(url, false, true);
    });

    // ============================================================
    // Initialize on DOM Ready
    // ============================================================
    document.addEventListener('DOMContentLoaded', function() {
        initMobileSidebarBehavior();
        initPageEnhancements(document);
        history.replaceState({ spa: true, url: window.location.href }, '', window.location.href);
    });

})();
