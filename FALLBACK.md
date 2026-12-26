# Choose between ChatGPT and AI Cheap on Windows and macOS

Use the floating menu to choose a provider for each type of work. The default **Auto** mode tries ChatGPT first and switches to AI Cheap when ChatGPT reports that your quota is exhausted.

The router covers existing and new local Codex chats that use the default OpenAI provider and share the same configuration directory. It works with Codex CLI and **Codex → This computer** in the ChatGPT desktop app. Regular Chat, web chats, cloud tasks and profiles that select a different provider are outside its scope.

**Use one installer per machine.** This guide covers `setup-router.py`. The [direct installer](README.md#direct-setup-requirements) sets AI Cheap as the default provider.

## Before you install

1. Install the ChatGPT desktop app or Codex CLI and [Python 3.14](https://www.python.org/downloads/) with Tk and `compression.zstd`. Keep that Python installation available because the router uses it at login. If you use Homebrew, install the matching Tk package as well.
2. Sign in to Codex with ChatGPT and send a test message. The router requires ChatGPT sign-in and an [AI Cheap API key](https://console.aicheap.io/) with access to your chosen model. An OpenAI API key alone will not work.
3. Finish any running Codex tasks. Quit the app with **Cmd+Q** on macOS or **Quit** in the Windows system tray if closing the window leaves it running.
4. If you already have a router or use AI Cheap as the default provider, see [Update or remove the router](#update-or-remove-the-router) first.

### Privacy and costs

Use the router only on a trusted personal computer. It receives requests and ChatGPT authentication headers over local HTTP on `127.0.0.1:49381` and connects to upstream services over HTTPS. Requests sent to AI Cheap use its own API key. The router does not forward ChatGPT authentication headers to AI Cheap.

**AI Cheap can receive the full request context**, including conversation history, source code, file contents and tool results. This applies both to manual selections and automatic switches. Only enable routing for data you can share with that service. Usage may incur charges. Install separately on each machine and keep credentials, login sessions and the `.codex` folder on their original machine.

## Install from a ZIP

[Download the latest ZIP](https://github.com/trungdlp/aicheap-setup/archive/refs/heads/main.zip), extract it, and open the folder containing `setup-router.py`. No administrator privileges are required.

| Platform | How to start |
| --- | --- |
| Windows | Double-click `Install-Windows.cmd`. If the Python launcher is missing, use the manual commands below. |
| macOS | Open Terminal in the extracted folder and run `bash Install-Mac.command`. Run it from your own desktop session without `sudo`. Allow background execution if macOS asks. |

Enter the AI Cheap key when prompted. The prompt hides what you type. The installer first checks for a saved key, then checks `AICHEAP_API_KEY`, then prompts you. It stores the key as plaintext in `~/.codex/aicheap-api-key` with restricted permissions. On Windows, `~` means your user folder. If you set `CODEX_HOME`, use that same directory for installation, Codex and all maintenance commands.

After installation, skip to [Verify the setup](#verify-the-setup).

## Install from a terminal

Use this method instead of the ZIP launcher. If you already extracted the ZIP, open a terminal in that folder and skip the first two lines.

### Windows PowerShell

```powershell
git clone https://github.com/trungdlp/aicheap-setup.git
cd aicheap-setup
py -3.14 setup-router.py install
py -3.14 setup-router.py status
```

If `py` is unavailable, check `python --version` and use `python` in place of `py -3.14` if it points to Python 3.14. The installer adds an **AI Cheap Codex Router** shortcut to your Startup folder. It starts the router with `pythonw.exe` at login.

### macOS Terminal

```sh
git clone https://github.com/trungdlp/aicheap-setup.git
cd aicheap-setup
python3.14 setup-router.py install
python3.14 setup-router.py status
```

The installer creates `~/Library/LaunchAgents/io.aicheap.codex-router.plist` and loads it with `launchctl` for your user account.

## Verify the setup

Look for `Running: True Configured: True Autostart: True`. Reopen the app, select **Codex → This computer**, send a message and run the status command again.

| Platform | Command |
| --- | --- |
| Windows | `py -3.14 setup-router.py status` |
| macOS | `python3.14 setup-router.py status` |

The last line shows the time, provider and HTTP status of the most recent response across all chats. HTTP 200 confirms that the provider accepted a request. Check the actual reply to confirm the task finished.

To test both routes, send `[cheap] Reply only with BLUE` and then `[gpt] Repeat the previous color` in the same chat. Check the status after each message. This test uses real accounts and can incur charges. It checks manual routing and context retention without exhausting your quota.

## Use the floating menu

**New installations start in English.** Open the floating button and choose **Language / Ngôn ngữ → Tiếng Việt** or **Language / Ngôn ngữ → English**. The menu updates immediately. The router saves your language in `~/.codex/aicheap-router/language.txt` separately from provider choices. Language selection does not affect task classification or the language of model replies.

The button starts near the lower-left corner of the screen. Drag it to move it. Select **Minimize** to leave a dot. Click the dot to expand it or right-click to access the menu.

To send code to AI Cheap and image generation to ChatGPT, choose **AI Cheap for code • ChatGPT for assets**. To change only one task, choose **Programming → Write & edit code → AI Cheap** or **Games & design → Images, sprites & textures → ChatGPT**.

Selections apply immediately to subsequent requests on this machine. **Last response** shows the latest status across the router.

| Menu group | Tasks you can configure separately |
| --- | --- |
| Programming | Writing and editing code, debugging, code review and optimization, testing and builds, Git |
| Games & design | Unity Editor and MCP, game design, UI/UX, images and sprites, 3D models, video and animation, music and sound effects |
| Other work | Image analysis, web search, documents, file management, planning, general chat |

### Provider choices

| Menu option | Behavior |
| --- | --- |
| Auto | Starts with ChatGPT. Switches to AI Cheap on a qualifying quota error. |
| ChatGPT | Uses only ChatGPT, even when out of quota. |
| AI Cheap | Sends eligible chat requests to AI Cheap. |
| Reverse Auto | Starts with AI Cheap. Retries with ChatGPT on HTTP 429, HTTP 5xx or a connection failure before receiving the response. It does not retry invalid credentials or interrupted streams. Both services may charge if the connection drops. |

### Presets and one-message overrides

Each preset replaces all 18 choices.

- **AI Cheap for code • ChatGPT for assets** sends image, 3D, video and audio tasks to ChatGPT. AI Cheap handles everything else.
- **Economy** also uses ChatGPT for image analysis, web search, UI/UX, planning, game design and code review. Other tasks go to AI Cheap.
- **Auto for all** resets every category to Auto.

The router classifies the latest message using English and Vietnamese keywords. Mixed requests can be misclassified. Split them into separate messages or start a message with `[gpt]`, `[cheap]`, `[auto]` or `[reverse]`. For example, `[gpt] Create a goldfish sprite` selects ChatGPT directly. Use `[asset]` to follow your image preference.

The menu selects the model provider for a request. Each plugin still uses its own service and permissions. Selecting a provider does not grant access to image, audio or video generation.

## How automatic switching works

In Auto mode, HTTP 429 with `usage_limit_reached` triggers a retry through AI Cheap. Each chat has its own cooldown. The router tries ChatGPT on the next eligible request after the cooldown expires. The wait is capped at five minutes and defaults to 60 seconds when no reset time is available. The router makes no background quota checks while idle.

Ordinary rate limits, HTTP 401 and network errors do not trigger ChatGPT-to-AI-Cheap switching. History compaction and requests without a valid session ID stay with ChatGPT. If a request routed to AI Cheap includes `previous_response_id`, the router returns HTTP 409 because AI Cheap cannot access the previous ChatGPT response.

Models, tools and context limits may differ. Codex may take longer to connect if it tries WebSocket first. This experimental integration depends on the Codex request format and provider error messages.

## Update or remove the router

### Update from the floating menu

Choose **Check for updates** or **Kiểm tra cập nhật**. The menu checks the latest commit on [main](https://github.com/trungdlp/aicheap-setup/tree/main). If the four installed program files match, the menu tells you that you are up to date. Documentation-only changes do not prompt an update.

Review the commit ID before choosing **Yes**. The updater downloads Python code from this repository, verifies the files against the selected GitHub tree, checks that they load, and backs up the previous code under `~/.codex/aicheap-router/backups/`. Only accept updates from a repository you trust. No Git client or GitHub login is required. Updates run only when requested.

The menu reloads when you dismiss the success message. New requests use the updated handler. Changes to startup behavior take effect at your next login. The updater leaves your API key, Codex configuration, language, task assignments, button position and compact state in place. If a download fails, check your connection or GitHub API rate limit and retry. An interrupted file replacement triggers rollback on a handled write error.

### Upgrade an older router without reinstalling

If your existing menu has no update command, [download the latest ZIP](https://github.com/trungdlp/aicheap-setup/archive/refs/heads/main.zip), extract it, open a terminal in the new folder, and run one command.

| Platform | One-time upgrade |
| --- | --- |
| Windows | `py -3.14 setup-router.py update` |
| macOS | `python3.14 setup-router.py update` |

Save your work, then sign out of Windows or macOS and sign back in once. Use the menu for future updates. This command upgrades the managed desktop router only. Direct AI Cheap installations have no floating menu.

### Uninstall

Fully quit Codex. Run the appropriate command from the repository folder.

| Platform | Uninstall command |
| --- | --- |
| Windows | `py -3.14 setup-router.py uninstall` |
| macOS | `python3.14 setup-router.py uninstall` |

Uninstall removes the managed proxy configuration and login startup entry. It keeps the API key, backups, status and preferences. Your saved choices remain in `~/.codex/aicheap-router/routes.json`. Reopen Codex when finished.

## Troubleshooting

- **No floating button.** Check status first. Test Tk with `py -3.14 -m tkinter` on Windows or `python3.14 -m tkinter` on macOS. If the test window opens, sign out of your computer and sign back in.
- **Port 49381 is busy or a custom URL is already set.** Check your existing proxy before installing. The installer refuses to overwrite an existing `openai_base_url`. The uninstall command manages only the router installed in `~/.codex/aicheap-router`.
- **AI Cheap is already the default.** Back up `config.toml`, remove the top-level `model_provider = "aicheap"` line and keep the provider table. Sign in with ChatGPT before installing the router.
- **The router stopped.** Quit Codex. Sign out and back in or reinstall the router. To recover manually, remove the line `openai_base_url = "http://127.0.0.1:49381/v1"` from `config.toml` and reopen Codex. Compare with `config.toml.backup-router-*` before restoring a full backup so you preserve newer edits.

For offline tests with simulated credentials, run `python3.14 -m unittest discover -s tests -v` on macOS or `py -3.14 -m unittest discover -s tests -v` on Windows.
