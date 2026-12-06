"""Trusted private-view adapter; never prints, writes responses, or auto-acknowledges."""

from uuid import uuid4

from .external_mcp_adapter import sha256


class PrivateResponsePresenter:
    """Callbacks belong to a trusted private UI, never a public export or logger.

    display(text) must visibly present/flush exact text, safely as plain text.
    acknowledge(digest) must obtain explicit confirmation of that displayed response
    and return its digest, or None. Saving a file is not presentation/confirmation.
    This is caller attestation, not independent proof of user receipt.
    """

    def __init__(self, *, display, acknowledge):
        self.display = display
        self.acknowledge = acknowledge

    def __call__(self, response):
        if not isinstance(response, str):
            raise TypeError("Exact response text is required")
        digest = sha256(response.encode("utf-8"))
        self.display(response)
        confirmed = self.acknowledge(digest)
        if confirmed is None:
            return None
        if confirmed != digest:
            raise ValueError("Presentation acknowledgement response identity mismatch")
        return "private-view-" + digest + "-" + uuid4().hex


def window_presenter():
    """Opt-in local plain-text window. Closing/cancelling is not acknowledgement.

    Requires a trusted local desktop (no screen sharing). No response is passed
    through process arguments, clipboard, files, stdout or public reports.
    """
    def show(response):
        import tkinter as tk
        from tkinter.scrolledtext import ScrolledText

        root = tk.Tk()
        confirmed = [None]
        digest = sha256(response.encode("utf-8"))
        try:
            root.title("GuardOn private response — human acknowledgement")
            tk.Label(root, text="Private benchmark content. No final-answer protection.\n"
                     "Acknowledge only after reading. Closing leaves delivery unknown.").pack()
            text = ScrolledText(root, width=100, height=30, undo=False, exportselection=False)
            text.pack()
            text.insert("1.0", response)
            if text.get("1.0", "end-1c") != response:
                raise ValueError("Private display changed the response; acknowledgement unavailable")
            text.configure(state="disabled")
            # Prevent default copy shortcuts from placing private text on the clipboard.
            text.bind("<<Copy>>", lambda event: "break")
            text.bind("<<Cut>>", lambda event: "break")
            tk.Label(root, text="Response SHA256: " + digest).pack()
            def acknowledge():
                confirmed[0] = digest
                root.quit()
            tk.Button(root, text="I have read this exact response", command=acknowledge).pack()
            tk.Button(root, text="Close without acknowledgement", command=root.quit).pack()
            root.protocol("WM_DELETE_WINDOW", root.quit)
            root.mainloop()
        finally:
            root.destroy()
        return confirmed[0]

    def present(response):
        confirmed = [None]
        adapter = PrivateResponsePresenter(display=lambda text: confirmed.__setitem__(0, show(text)),
                                           acknowledge=lambda digest: confirmed[0])
        return adapter(response)
    return present
