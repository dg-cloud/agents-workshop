# 2. Documents

## What if

What if the agent wrote the document with you? It builds a November spending report on a page beside the
chat, then changes it when you ask: move a section, shorten the summary, or explain a sentence you select.

## Run it

```
uv run workshop run 2
```

In a terminal this serves the page at <http://localhost:8765>. Ask "Build my November spending report",
then ask for an edit, or select text in the page and click "Ask about this".

Without a terminal (or with input redirected), it builds the report, asks for one edit, and prints the
steps and the final Markdown. Set `WORKSHOP_SERVE=1` to serve the page on a remote box.

## How it's built

| Building block | Where |
|---|---|
| The document, with a version number per section so the page flashes only what changed | `document.py:19`, `document.py:37` |
| One tool per editing verb: read, write a section, replace text, rename, remove, move | `document.py:61` to `document.py:137` |
| 1.5's agent cloned as Studio with those tools and how to edit with a reader | `agent.py:15` |
| A RunHooks subclass that records every tool call as an event | `backend/server.py:71` |
| Tool calls run one at a time, so sections land in the order the model asked for | `backend/server.py:41` |
| The conversation carries over between questions (`to_input_list()`) | `backend/server.py:114`, `backend/server.py:124` |
| Selected text sent with the message | `backend/server.py:106` |
| The page: a document that redraws only changed sections, and a chat with one chip per tool call | `web/index.html:213`, `web/index.html:261` |
| "Ask about this" on selected text | `web/index.html:353` |
| Polling `/state` every 400ms, reloading when the server restarts | `web/index.html:392` |

The page loads its Markdown renderer (`web/marked.min.js`, marked 12.0.2) from the studio server, so it works
offline. The server listens on 127.0.0.1 unless `WORKSHOP_SERVE` is set.
