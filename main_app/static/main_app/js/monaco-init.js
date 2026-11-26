// Monaco Editor initialization for code blocks
(function() {
    'use strict';

    // Wait for Monaco to load
    function initMonaco() {
        require.config({
            paths: {
                'vs': 'https://cdn.jsdelivr.net/npm/monaco-editor@0.45.0/min/vs'
            }
        });

        require(['vs/editor/editor.main'], function() {
            // Check if dark mode is active - check both body and html
            const isDarkMode = document.body.classList.contains('dark-mode') ||
                              document.documentElement.classList.contains('dark-mode');
            defineThemes();
            const theme = isDarkMode ? 'kursiki-dark' : 'kursiki-light';

            // Find all Monaco code blocks
            const codeBlocks = document.querySelectorAll('.monaco-code-block');

            codeBlocks.forEach((block, index) => {
                const language = block.getAttribute('data-language') || 'plaintext';
                const code = block.getAttribute('data-code') || '';

                // Decode HTML entities, bez pustych linii na końcu
                const decodedCode = decodeHTMLEntities(code).replace(/\s+$/, '');

                // Create container with unique ID
                const editorId = `monaco-editor-${index}`;
                const lineCount = decodedCode.split('\n').length;

                // Add class based on line count
                let containerClass = 'monaco-editor-container';
                if (lineCount === 1) {
                    containerClass += ' single-line';
                } else if (lineCount === 2) {
                    containerClass += ' two-lines';
                }

                block.innerHTML = `<div class="code-header"><span class="code-lang">${languageLabel(language)}</span></div>` +
                    `<div id="${editorId}" class="${containerClass}"></div>`;

                // Get the container
                const container = document.getElementById(editorId);

                // Adjust height based on line count
                const lineHeight = 24;
                let calculatedHeight;
                if (lineCount === 1) {
                    calculatedHeight = 55;  // Compact for single line with padding
                } else if (lineCount === 2) {
                    calculatedHeight = 75;  // Medium for 2 lines with padding
                } else {
                    const minHeight = 100;
                    const padding = 60;  // Extra padding for editor chrome
                    // No max height - auto-adjust to content with extra padding
                    calculatedHeight = Math.max(minHeight, lineCount * lineHeight + padding);
                }

                container.style.height = `${calculatedHeight}px`;

                // Create editor
                const editor = monaco.editor.create(container, {
                    value: decodedCode,
                    language: language,
                    theme: theme,
                    readOnly: true,
                    minimap: { enabled: false },
                    scrollBeyondLastLine: false,
                    lineNumbers: 'on',
                    glyphMargin: false,
                    folding: false,
                    lineDecorationsWidth: 14,
                    lineNumbersMinChars: 3,
                    guides: { indentation: true },
                    stickyScroll: { enabled: false },
                    domReadOnly: true,
                    renderLineHighlight: 'none',
                    overviewRulerLanes: 0,
                    hideCursorInOverviewRuler: true,
                    overviewRulerBorder: false,
                    automaticLayout: true,
                    fontSize: 15,
                    lineHeight: 24,
                    padding: { top: 14, bottom: 14 },
                    fontFamily: "'Fira Code', 'Consolas', 'Monaco', 'Courier New', monospace",
                    fontLigatures: false,
                    contextmenu: false,
                    wordWrap: 'off',
                    // Completely disable vertical scrolling to prevent scroll blocking
                    scrollbar: {
                        vertical: 'hidden',
                        horizontal: 'auto',
                        useShadows: false,
                        horizontalScrollbarSize: 10,
                        alwaysConsumeMouseWheel: false,  // Don't capture mouse wheel events
                        handleMouseWheel: false  // Don't handle mouse wheel at all
                    }
                });

                // Prevent Monaco's scrollable overlay from capturing scroll events
                // This fixes the issue where page scroll gets blocked when mouse is over code blocks
                setTimeout(() => {
                    const domNode = editor.getDomNode();
                    if (domNode) {
                        // Find Monaco's scrollable element and disable vertical scroll capture
                        const scrollableElement = domNode.querySelector('.monaco-scrollable-element');
                        if (scrollableElement) {
                            scrollableElement.style.overflowY = 'hidden';
                        }
                    }
                }, 150);

                // Adjust height to actual content after layout
                setTimeout(() => {
                    const contentHeight = editor.getContentHeight();
                    container.style.height = `${contentHeight}px`;
                    editor.layout();
                }, 100);

                // Store editor reference for theme updates
                block.monacoEditor = editor;

                // Add copy button
                addCopyButton(block, decodedCode);
            });

            // Listen for theme changes
            observeThemeChanges();
        });
    }

    const LANGUAGE_LABELS = {
        sql: 'SQL', mysql: 'SQL', csharp: 'C#', cpp: 'C++', c: 'C', python: 'Python',
        javascript: 'JavaScript', typescript: 'TypeScript', html: 'HTML', css: 'CSS',
        php: 'PHP', shell: 'Terminal', bash: 'Terminal', powershell: 'PowerShell',
        json: 'JSON', xml: 'XML', yaml: 'YAML', java: 'Java', markdown: 'Markdown',
        dockerfile: 'Dockerfile', ini: 'Konfiguracja', plaintext: 'Tekst'
    };

    function languageLabel(language) {
        return LANGUAGE_LABELS[language] || (language || 'kod').toUpperCase();
    }

    let themesDefined = false;
    function defineThemes() {
        if (themesDefined) return;
        themesDefined = true;
        monaco.editor.defineTheme('kursiki-light', {
            base: 'vs',
            inherit: true,
            rules: [
                { token: 'comment', foreground: '6a737d', fontStyle: 'italic' },
                { token: 'keyword', foreground: 'cf222e' },
                { token: 'operator.sql', foreground: 'cf222e' },
                { token: 'string', foreground: '0a3069' },
                { token: 'number', foreground: '0550ae' },
                { token: 'type', foreground: '8250df' },
                { token: 'predefined', foreground: '0550ae' },
                { token: 'tag', foreground: '116329' },
                { token: 'attribute.name', foreground: '0550ae' },
                { token: 'attribute.value', foreground: '0a3069' },
                { token: 'delimiter', foreground: '24292f' },
                { token: 'identifier', foreground: '24292f' },
                { token: 'variable', foreground: '953800' }
            ],
            colors: {
                'editor.background': '#f8fafc',
                'editor.foreground': '#24292f',
                'editorLineNumber.foreground': '#a0aec0',
                'editorLineNumber.activeForeground': '#64748b',
                'editorIndentGuide.background1': '#e2e8f0',
                'editor.selectionBackground': '#c7d2fe',
                'editor.inactiveSelectionBackground': '#e0e7ff'
            }
        });
        monaco.editor.defineTheme('kursiki-dark', {
            base: 'vs-dark',
            inherit: true,
            rules: [
                { token: 'comment', foreground: '8b949e', fontStyle: 'italic' },
                { token: 'keyword', foreground: 'ff7b72' },
                { token: 'operator.sql', foreground: 'ff7b72' },
                { token: 'string', foreground: 'a5d6ff' },
                { token: 'number', foreground: '79c0ff' },
                { token: 'type', foreground: 'd2a8ff' },
                { token: 'predefined', foreground: '79c0ff' },
                { token: 'tag', foreground: '7ee787' },
                { token: 'attribute.name', foreground: '79c0ff' },
                { token: 'attribute.value', foreground: 'a5d6ff' },
                { token: 'delimiter', foreground: 'c9d1d9' },
                { token: 'identifier', foreground: 'e6edf3' },
                { token: 'variable', foreground: 'ffa657' }
            ],
            colors: {
                'editor.background': '#0f172a',
                'editor.foreground': '#e6edf3',
                'editorLineNumber.foreground': '#475569',
                'editorLineNumber.activeForeground': '#94a3b8',
                'editorIndentGuide.background1': '#1e293b',
                'editor.selectionBackground': '#334155'
            }
        });
    }

    // Decode HTML entities
    function decodeHTMLEntities(text) {
        const textarea = document.createElement('textarea');
        textarea.innerHTML = text;
        return textarea.value;
    }

    // Add copy button to code block
    function addCopyButton(block, code) {
        const copyBtn = document.createElement('button');
        copyBtn.className = 'monaco-copy-btn';
        const idle = '<i class="far fa-copy"></i><span>Kopiuj</span>';
        copyBtn.type = 'button';
        copyBtn.innerHTML = idle;
        copyBtn.setAttribute('aria-label', 'Kopiuj kod');

        copyBtn.addEventListener('click', function() {
            navigator.clipboard.writeText(code).then(() => {
                copyBtn.innerHTML = '<i class="fas fa-check"></i><span>Skopiowano</span>';
                copyBtn.classList.add('copied');
                setTimeout(() => {
                    copyBtn.innerHTML = idle;
                    copyBtn.classList.remove('copied');
                }, 2000);
            }).catch(err => {
                console.error('Failed to copy:', err);
                copyBtn.innerHTML = '<i class="fas fa-xmark"></i><span>Błąd</span>';
                setTimeout(() => {
                    copyBtn.innerHTML = idle;
                }, 2000);
            });
        });

        (block.querySelector('.code-header') || block).appendChild(copyBtn);
    }

    // Observe theme changes and update Monaco editors
    function observeThemeChanges() {
        const observer = new MutationObserver(function(mutations) {
            mutations.forEach(function(mutation) {
                if (mutation.attributeName === 'class') {
                    const isDarkMode = document.body.classList.contains('dark-mode') ||
                                      document.documentElement.classList.contains('dark-mode');
                    const theme = isDarkMode ? 'kursiki-dark' : 'kursiki-light';

                    // Update all editors
                    document.querySelectorAll('.monaco-code-block').forEach(block => {
                        if (block.monacoEditor) {
                            monaco.editor.setTheme(theme);
                        }
                    });
                }
            });
        });

        // Observe both body and html elements
        observer.observe(document.body, {
            attributes: true,
            attributeFilter: ['class']
        });

        observer.observe(document.documentElement, {
            attributes: true,
            attributeFilter: ['class']
        });
    }

    // Initialize when DOM and Monaco are ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initMonaco);
    } else {
        initMonaco();
    }
})();
