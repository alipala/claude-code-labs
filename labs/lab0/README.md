# Lab 0: Setup

**When:** before the course · **Time:** 10 minutes

Get your computer ready, so that Lab 1 can start on time. At the end, one command tells you whether everything is in place.

**How to read the commands.** A line that starts with `$` is typed in a terminal. Type the line without the `$`.

## Steps

### 1. Get the lab repository

Pick a folder where you keep code, for example `~/code`.

- Not inside another git repository.
- Not in a folder that iCloud, OneDrive or Dropbox syncs.
- On Windows, work inside WSL.

```
$ git clone https://github.com/alipala/claude-code-labs.git
$ cd claude-code-labs
```

### 2. Check Python and Git

```
$ python3 --version
$ git config --global user.name "Your Name"
$ git config --global user.email you@example.com
```

> **You should see:** Python 3.11 or newer.

The labs use only Python's standard library: there is nothing to `pip install`.

### 3. Install Claude Code

| Your computer | Type |
|---|---|
| macOS | `brew install --cask claude-code` |
| Windows | `winget install Anthropic.ClaudeCode` |
| Linux, WSL, or macOS without Homebrew | `curl -fsSL https://claude.ai/install.sh \| bash` |

Then open a new terminal and type:

```
$ claude --version
```

> **You should see:** a version number.

You need a paid Claude plan or a Claude Console account. Other ways to install: https://code.claude.com/docs/en/setup

### 4. Start Claude and ask one question

In the `claude-code-labs` folder:

```
$ claude
```

1. The first time, a browser opens so that you can log in.
2. If Claude asks whether you trust this folder, answer yes.
3. Type this question into Claude:

   ```
   What files are in this project?
   ```

4. Leave with `/exit`.

> **You should see:** a short description of the folders.

### 5. Install VS Code and the Claude Code extension

1. Install VS Code.
2. In its Extensions view, search for **Claude Code** and install it.
3. Open the `claude-code-labs` folder in VS Code.

> **You should see:** the Claude icon (an orange starburst) at the top right of the editor.

## Check

```
$ python3 labs/check.py 0
```

PASS means:

- Python is new enough
- Git knows your name
- Claude Code is installed
- the tests of the sample project pass

## If something fails

| You see | Do this |
|---|---|
| `claude: command not found` | Open a new terminal and try again. |
| `python3` does not exist on Windows | Work inside WSL. |
| `zsh: command not found: $` | You typed the `$`. Type the line without it. |
| Anything else | Bring it to the first session. We start with a short round for setup problems. |
