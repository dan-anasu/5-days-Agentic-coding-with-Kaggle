// Client-side Javascript for BigQuery Pulse

document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const refreshBtn = document.getElementById('refreshBtn');
    const refreshIcon = document.getElementById('refreshIcon');
    const exportCsvBtn = document.getElementById('exportCsvBtn');
    const themeToggleBtn = document.getElementById('themeToggleBtn');
    const sunIcon = themeToggleBtn.querySelector('.icon-sun');
    const moonIcon = themeToggleBtn.querySelector('.icon-moon');
    const cacheText = document.getElementById('cacheText');
    const searchInput = document.getElementById('searchInput');
    const searchClearBtn = document.getElementById('searchClearBtn');
    const filtersContainer = document.getElementById('filtersContainer');
    const cardsList = document.getElementById('cardsList');
    
    // Sidebar Elements
    const sidebar = document.getElementById('sidebar');
    const sidebarEmptyState = document.getElementById('sidebarEmptyState');
    const tweetComposerPanel = document.getElementById('tweetComposerPanel');
    const closeComposerBtn = document.getElementById('closeComposerBtn');
    
    const previewCategory = document.getElementById('previewCategory');
    const previewDate = document.getElementById('previewDate');
    const previewTitle = document.getElementById('previewTitle');
    const previewBody = document.getElementById('previewBody');
    const previewLink = document.getElementById('previewLink');
    
    const tweetText = document.getElementById('tweetText');
    const tweetBtn = document.getElementById('tweetBtn');
    const charCount = document.getElementById('charCount');
    const charProgress = document.getElementById('charProgress');
    const toastContainer = document.getElementById('toastContainer');
    
    // SVG Circular Progress config
    const ringCircumference = 2 * Math.PI * 11; // r=11 => ~69.115
    charProgress.style.strokeDasharray = ringCircumference;
    charProgress.style.strokeDashoffset = ringCircumference;

    // App State
    let allUpdates = [];
    let selectedUpdateId = null;
    let currentFilter = 'all';
    let searchQuery = '';

    // Theme Toggle Logic
    themeToggleBtn.addEventListener('click', () => {
        const isLightTheme = document.body.classList.toggle('light-theme');
        document.body.classList.toggle('dark-theme', !isLightTheme);
        
        // Toggle icon visibility
        if (isLightTheme) {
            sunIcon.style.display = 'none';
            moonIcon.style.display = 'block';
            localStorage.setItem('theme', 'light');
        } else {
            sunIcon.style.display = 'block';
            moonIcon.style.display = 'none';
            localStorage.setItem('theme', 'dark');
        }
    });

    // Restore saved theme on load
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'light') {
        document.body.classList.add('light-theme');
        document.body.classList.remove('dark-theme');
        sunIcon.style.display = 'none';
        moonIcon.style.display = 'block';
    } else {
        document.body.classList.add('dark-theme');
        document.body.classList.remove('light-theme');
        sunIcon.style.display = 'block';
        moonIcon.style.display = 'none';
    }

    // Init App
    fetchReleaseNotes(false);

    // Event Listeners
    refreshBtn.addEventListener('click', () => {
        fetchReleaseNotes(true);
    });

    exportCsvBtn.addEventListener('click', () => {
        const targetUpdates = getFilteredUpdates();
        if (targetUpdates.length === 0) {
            showToast('No updates to export.', 'error');
            return;
        }
        
        // CSV Headers: ID, Date, Category, Title, Link, Text Content
        const headers = ['ID', 'Date', 'Category', 'Title', 'Link', 'Content'];
        
        const rows = targetUpdates.map(update => [
            update.id,
            update.date,
            update.category,
            extractTitle(update),
            update.link,
            update.text_content
        ]);
        
        // Escape helper for CSV cells
        const escapeCsv = (val) => {
            if (val === null || val === undefined) return '';
            let stringVal = String(val);
            stringVal = stringVal.replace(/"/g, '""');
            if (stringVal.includes(',') || stringVal.includes('\n') || stringVal.includes('"') || stringVal.includes('\r')) {
                return `"${stringVal}"`;
            }
            return stringVal;
        };
        
        const csvContent = [
            headers.map(escapeCsv).join(','),
            ...rows.map(row => row.map(escapeCsv).join(','))
        ].join('\n');
        
        // Create Blob and trigger download
        const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.setAttribute('href', url);
        
        // Format filename: bigquery_updates_YYYY-MM-DD.csv
        const dateStr = new Date().toISOString().split('T')[0];
        link.setAttribute('download', `bigquery_updates_${dateStr}.csv`);
        link.style.visibility = 'hidden';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        
        showToast(`Successfully exported ${targetUpdates.length} updates to CSV!`, 'success');
    });

    searchInput.addEventListener('input', (e) => {
        searchQuery = e.target.value.toLowerCase().trim();
        searchClearBtn.style.display = searchQuery ? 'block' : 'none';
        renderCards();
    });

    searchInput.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            searchInput.value = '';
            searchQuery = '';
            searchClearBtn.style.display = 'none';
            searchInput.blur();
            renderCards();
        }
    });

    searchClearBtn.addEventListener('click', () => {
        searchInput.value = '';
        searchQuery = '';
        searchClearBtn.style.display = 'none';
        searchInput.focus();
        renderCards();
    });

    filtersContainer.addEventListener('click', (e) => {
        if (e.target.classList.contains('filter-tab')) {
            document.querySelectorAll('.filter-tab').forEach(tab => tab.classList.remove('active'));
            e.target.classList.add('active');
            currentFilter = e.target.dataset.category;
            renderCards();
        }
    });

    closeComposerBtn.addEventListener('click', deselectUpdate);

    tweetText.addEventListener('input', updateCharCount);

    tweetBtn.addEventListener('click', () => {
        const text = tweetText.value.trim();
        if (!text) return;
        
        // Open Twitter/X Web Intent
        const twitterUrl = `https://twitter.com/intent/tweet?text=${encodeURIComponent(text)}`;
        window.open(twitterUrl, '_blank', 'noopener,noreferrer');
        showToast('Successfully opened Twitter composer!', 'success');
    });

    // Tag clicks inside composer
    document.querySelectorAll('.tag-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const tag = btn.dataset.tag;
            const currentVal = tweetText.value;
            if (!currentVal.includes(tag)) {
                // Add tag
                tweetText.value = currentVal.trim() + ' ' + tag;
                updateCharCount();
            }
        });
    });

    // Close sidebar if clicking outside on mobile
    document.addEventListener('click', (e) => {
        if (window.innerWidth <= 1024) {
            if (sidebar.classList.contains('open') && 
                !sidebar.contains(e.target) && 
                !cardsList.contains(e.target)) {
                deselectUpdate();
            }
        }
    });

    // API Call: Fetch Release Notes (Asynchronously)
    async function fetchReleaseNotes(forceRefresh = false, isQuiet = false) {
        if (!isQuiet) setLoadingState(true);
        const url = `/api/release-notes${forceRefresh ? '?refresh=true' : ''}`;
        
        try {
            const response = await fetch(url);
            if (!response.ok) {
                const errData = await response.json();
                throw new Error(errData.error || `HTTP error! Status: ${response.status}`);
            }
            
            const res = await response.json();
            const newUpdates = res.updates || [];
            
            const changed = JSON.stringify(newUpdates) !== JSON.stringify(allUpdates);
            allUpdates = newUpdates;
            
            // Format Status Text
            const cachedTime = new Date(res.cached_at * 1000);
            const timeString = cachedTime.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            cacheText.textContent = `Sync: ${timeString}`;
            document.querySelector('.status-dot').className = 'status-dot';
            
            if (forceRefresh) {
                showToast('Release notes synchronized successfully.', 'success');
            }
            
            // Reselect if the current selected item still exists
            if (selectedUpdateId && !allUpdates.some(u => u.id === selectedUpdateId)) {
                deselectUpdate();
            }

            // Show export button if updates are loaded
            if (allUpdates.length > 0) {
                exportCsvBtn.style.display = 'inline-flex';
            } else {
                exportCsvBtn.style.display = 'none';
            }
            
            if (changed || !isQuiet) {
                renderCards();
            }
        } catch (err) {
            console.error(err);
            if (!isQuiet) {
                showToast(`Sync Failed: ${err.message}`, 'error');
            }
            document.querySelector('.status-dot').className = 'status-dot error';
            cacheText.textContent = 'Sync Failed';
            
            if (allUpdates.length === 0) {
                renderEmptyState('Failed to fetch updates. Please verify your connection.');
            }
        } finally {
            if (!isQuiet) setLoadingState(false);
        }
    }

    // Set Loading States (Spinners / Skeletons)
    function setLoadingState(isLoading) {
        if (isLoading) {
            refreshBtn.classList.add('loading');
            refreshBtn.disabled = true;
            document.querySelector('.status-dot').className = 'status-dot syncing';
            cacheText.textContent = 'Syncing...';
            
            // Show skeletons
            cardsList.innerHTML = `
                <div class="skeleton-card"></div>
                <div class="skeleton-card"></div>
                <div class="skeleton-card"></div>
            `;
        } else {
            refreshBtn.classList.remove('loading');
            refreshBtn.disabled = false;
        }
    }

    // Filter and Search logic, then Render
    function renderCards() {
        const filtered = allUpdates.filter(update => {
            // Category filter
            let catMatch = false;
            const itemCat = update.category.toLowerCase();
            
            if (currentFilter === 'all') {
                catMatch = true;
            } else if (currentFilter === 'other') {
                const knownCats = ['feature', 'announcement', 'deprecation', 'issue', 'resolved'];
                catMatch = !knownCats.some(c => itemCat.includes(c));
            } else {
                catMatch = itemCat.includes(currentFilter);
            }
            
            // Search Query filter
            let searchMatch = true;
            if (searchQuery) {
                searchMatch = update.date.toLowerCase().includes(searchQuery) ||
                              update.category.toLowerCase().includes(searchQuery) ||
                              update.text_content.toLowerCase().includes(searchQuery);
            }
            
            return catMatch && searchMatch;
        });

        if (filtered.length === 0) {
            renderEmptyState('No release notes found matching your filters/keywords.');
            return;
        }

        // Group by Date to display nice headers
        cardsList.innerHTML = '';
        let lastDate = '';
        
        filtered.forEach(update => {
            // Render Date Divider if date changes
            if (update.date !== lastDate) {
                const divider = document.createElement('div');
                divider.className = 'date-divider';
                divider.innerHTML = `<span>${update.date}</span>`;
                cardsList.appendChild(divider);
                lastDate = update.date;
            }

            // Create Card Element
            const card = document.createElement('div');
            card.className = `release-card ${selectedUpdateId === update.id ? 'selected' : ''}`;
            card.dataset.id = update.id;
            card.setAttribute('tabindex', '0');
            card.setAttribute('role', 'button');
            card.setAttribute('aria-label', `Release update from ${update.date}: ${update.category}`);
            
            // Category badge class
            const badgeClass = getBadgeClass(update.category);
            
            // Truncated preview text
            const previewText = update.text_content.length > 200 
                ? update.text_content.substring(0, 197) + '...'
                : update.text_content;

            card.innerHTML = `
                <div class="card-header">
                    <div class="card-meta">
                        <span class="category-badge ${badgeClass}">${update.category}</span>
                    </div>
                    <span class="card-date">${update.date}</span>
                </div>
                <h3 class="release-title">${extractTitle(update)}</h3>
                <div class="release-content">
                    <p>${previewText}</p>
                </div>
                <div class="card-actions-row">
                    <button class="action-trigger" data-action="copy" title="Copy to Clipboard">
                        <svg class="icon-stroke" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                            <rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>
                            <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
                        </svg>
                        <span>Copy</span>
                    </button>
                    <button class="action-trigger" data-action="tweet">
                        <svg viewBox="0 0 24 24">
                            <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>
                        </svg>
                        <span>Select & Share</span>
                    </button>
                </div>
            `;

            // Bind Copy Button
            const copyBtn = card.querySelector('[data-action="copy"]');
            copyBtn.addEventListener('click', (e) => {
                e.stopPropagation(); // Avoid selecting the card
                const textToCopy = `BigQuery ${update.category} - ${update.date}\nTitle: ${extractTitle(update)}\n\n${update.text_content}\n\nLink: ${update.link}`;
                navigator.clipboard.writeText(textToCopy).then(() => {
                    showToast('Copied update to clipboard!', 'success');
                    const btnSpan = copyBtn.querySelector('span');
                    const origText = btnSpan.textContent;
                    btnSpan.textContent = 'Copied!';
                    setTimeout(() => {
                        btnSpan.textContent = origText;
                    }, 2000);
                }).catch(err => {
                    console.error(err);
                    showToast('Failed to copy text.', 'error');
                });
            });

            // Card Click Event (Whole card selection)
            card.addEventListener('click', (e) => {
                // If they clicked a link inside the card, or the copy button, don't trigger select
                if (e.target.tagName === 'A' || copyBtn.contains(e.target)) return;
                selectUpdate(update);
            });

            // Keydown listener for keyboard accessibility
            card.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    selectUpdate(update);
                }
            });

            cardsList.appendChild(card);
        });
    }

    // Helper: Select an update and populate composer
    function selectUpdate(update) {
        selectedUpdateId = update.id;
        
        // Highlight active card
        document.querySelectorAll('.release-card').forEach(card => {
            if (card.dataset.id === update.id) {
                card.classList.add('selected');
            } else {
                card.classList.remove('selected');
            }
        });

        // Populate sidebar preview
        previewCategory.className = `category-badge ${getBadgeClass(update.category)}`;
        previewCategory.textContent = update.category;
        previewDate.textContent = update.date;
        previewTitle.textContent = extractTitle(update);
        previewBody.innerHTML = update.html_content;
        
        // Inject Copy Code buttons for code blocks
        previewBody.querySelectorAll('pre').forEach(pre => {
            pre.style.position = 'relative';
            const copyCodeBtn = document.createElement('button');
            copyCodeBtn.className = 'copy-code-btn';
            copyCodeBtn.innerHTML = `
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>
                    <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
                </svg>
            `;
            copyCodeBtn.title = 'Copy code block';
            
            copyCodeBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                const codeText = pre.innerText || pre.textContent;
                navigator.clipboard.writeText(codeText.trim()).then(() => {
                    showToast('Code block copied!', 'success');
                    copyCodeBtn.classList.add('copied');
                    setTimeout(() => {
                        copyCodeBtn.classList.remove('copied');
                    }, 2000);
                }).catch(err => {
                    console.error(err);
                    showToast('Failed to copy code.', 'error');
                });
            });
            pre.appendChild(copyCodeBtn);
        });

        previewLink.href = update.link;

        // Generate Tweet Draft
        tweetText.value = generateTweetDraft(update);
        updateCharCount();

        // Reveal panel
        sidebarEmptyState.style.display = 'none';
        tweetComposerPanel.style.display = 'flex';

        // Support mobile slide up
        sidebar.classList.add('open');
    }

    // Helper: Deselect
    function deselectUpdate() {
        selectedUpdateId = null;
        document.querySelectorAll('.release-card').forEach(card => card.classList.remove('selected'));
        
        // Toggle panel
        sidebarEmptyState.style.display = 'flex';
        tweetComposerPanel.style.display = 'none';
        
        // Support mobile
        sidebar.classList.remove('open');
    }

    // Generate dynamic Tweet text draft
    function generateTweetDraft(update) {
        const header = `🚀 BigQuery ${update.category}: `;
        const tags = `\n\n#BigQuery #GCP`;
        const linkStr = `\n\nDetails: ${update.link}`;
        
        // X.com counts any URL as 23 characters
        const urlCost = 23;
        // Draft format: Header + Title + \n\n + Snippet + Link + Tags
        // Let's compute fixed character length
        const titleText = extractTitle(update);
        const fixedLength = header.length + titleText.length + 4 + urlCost + tags.length + 9; // spacing
        const limitBudget = 280 - fixedLength;
        
        let snippet = update.text_content;
        if (snippet.length > limitBudget) {
            snippet = snippet.substring(0, limitBudget - 3) + '...';
        }
        
        return `${header}${titleText}\n\n${snippet}${linkStr}${tags}`;
    }

    // Real-time Character Counter & Circle SVG renderer
    function updateCharCount() {
        const text = tweetText.value;
        const currentLen = text.length;
        
        // Calculate length reflecting the 23-char count for URLs
        const adjustedLen = calculateTwitterLength(text);
        const remaining = 280 - adjustedLen;
        
        charCount.textContent = remaining;
        
        // Colors & warning classes
        if (remaining < 0) {
            charCount.className = 'char-count error';
            tweetBtn.disabled = true;
            charProgress.style.stroke = 'var(--cat-issue)';
        } else if (remaining <= 20) {
            charCount.className = 'char-count warning';
            tweetBtn.disabled = false;
            charProgress.style.stroke = 'var(--cat-deprecation)';
        } else {
            charCount.className = 'char-count';
            tweetBtn.disabled = currentLen === 0;
            charProgress.style.stroke = 'var(--accent-blue)';
        }
        
        // SVG circle progress dash offset
        const percentage = Math.min(adjustedLen / 280, 1);
        const offset = ringCircumference - (percentage * ringCircumference);
        charProgress.style.strokeDashoffset = offset;
    }

    // Utility: Calculate length considering Twitter URL shortening
    function calculateTwitterLength(text) {
        // Regex to match URLs
        const urlRegex = /https?:\/\/[^\s$.?#].[^\s]*/gi;
        const urls = text.match(urlRegex) || [];
        
        let length = text.length;
        urls.forEach(url => {
            // Subtract literal URL length, add 23 characters
            length = length - url.length + 23;
        });
        
        return length;
    }

    // Utility: Get badge class
    function getBadgeClass(category) {
        const cat = category.toLowerCase();
        if (cat.includes('feature')) return 'badge-feature';
        if (cat.includes('announcement')) return 'badge-announcement';
        if (cat.includes('deprecation')) return 'badge-deprecation';
        if (cat.includes('issue')) return 'badge-issue';
        if (cat.includes('resolved')) return 'badge-resolved';
        return 'badge-other';
    }

    // Utility: Extract title from update. First line or sentence.
    function extractTitle(update) {
        // Some release notes have a strong heading or clean first line.
        // Let's grab the first sentence or first 60 chars of the text content.
        const text = update.text_content.trim();
        if (!text) return `${update.category} Update`;
        
        const lines = text.split('\n');
        let titleCandidate = lines[0].trim();
        
        // Clean markdown/HTML styling remnants if any
        titleCandidate = titleCandidate.replace(/^[#*-\s]+/, '');
        
        // If it's too long, truncate it nicely to first clause or 60 chars
        if (titleCandidate.length > 70) {
            const firstPeriod = titleCandidate.indexOf('.');
            if (firstPeriod > 10 && firstPeriod < 70) {
                titleCandidate = titleCandidate.substring(0, firstPeriod);
            } else {
                titleCandidate = titleCandidate.substring(0, 67) + '...';
            }
        }
        
        // Fallback for empty/short titles
        if (titleCandidate.length < 3) {
            return `${update.category} Release`;
        }
        
        return titleCandidate;
    }

    // Render Empty State
    function renderEmptyState(message) {
        cardsList.innerHTML = `
            <div class="no-results">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="var(--text-muted)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-bottom:12px;">
                    <circle cx="11" cy="11" r="8"/>
                    <line x1="21" y1="21" x2="16.65" y2="16.65"/>
                </svg>
                <h3>No Updates Found</h3>
                <p>${message}</p>
                <button class="btn-link" id="resetFiltersBtn" style="margin-top:16px; background:none; border:none; color:var(--accent-blue); font-weight:600; cursor:pointer; text-decoration:underline;">Reset Search & Filters</button>
            </div>
        `;
        
        const resetBtn = document.getElementById('resetFiltersBtn');
        if (resetBtn) {
            resetBtn.addEventListener('click', () => {
                searchInput.value = '';
                searchQuery = '';
                searchClearBtn.style.display = 'none';
                currentFilter = 'all';
                document.querySelectorAll('.filter-tab').forEach(tab => {
                    tab.classList.remove('active');
                    if (tab.dataset.category === 'all') tab.classList.add('active');
                });
                renderCards();
            });
        }
    }

    // Show Toast Notification
    function showToast(message, type = 'success') {
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        
        // SVG Icon based on type
        let icon = '';
        if (type === 'success') {
            icon = `
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                    <polyline points="20 6 9 17 4 12"/>
                </svg>
            `;
        } else {
            icon = `
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#ef4444" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                    <circle cx="12" cy="12" r="10"/>
                    <line x1="12" y1="8" x2="12" y2="12"/>
                    <line x1="12" y1="16" x2="12.01" y2="16"/>
                </svg>
            `;
        }
        
        toast.innerHTML = `
            ${icon}
            <span>${message}</span>
            <button class="toast-close">&times;</button>
        `;
        
        toast.querySelector('.toast-close').addEventListener('click', () => {
            toast.remove();
        });
        
        toastContainer.appendChild(toast);
        
        // Auto-remove after 4 seconds
        setTimeout(() => {
            toast.style.animation = 'fadeIn 0.3s ease-out reverse forwards';
            setTimeout(() => {
                toast.remove();
            }, 300);
        }, 4000);
    }

    // Helper: Retrieve currently active filtered release notes
    function getFilteredUpdates() {
        return allUpdates.filter(update => {
            let catMatch = false;
            const itemCat = update.category.toLowerCase();
            
            if (currentFilter === 'all') {
                catMatch = true;
            } else if (currentFilter === 'other') {
                const knownCats = ['feature', 'announcement', 'deprecation', 'issue', 'resolved'];
                catMatch = !knownCats.some(c => itemCat.includes(c));
            } else {
                catMatch = itemCat.includes(currentFilter);
            }
            
            let searchMatch = true;
            if (searchQuery) {
                searchMatch = update.date.toLowerCase().includes(searchQuery) ||
                              update.category.toLowerCase().includes(searchQuery) ||
                              update.text_content.toLowerCase().includes(searchQuery);
            }
            
            return catMatch && searchMatch;
        });
    }

    // Quiet background sync every 5 minutes
    setInterval(() => {
        fetchReleaseNotes(false, true);
    }, 300000);
});
