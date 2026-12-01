"""Run filesystem work off Tk and deliver results through Tk's event loop."""
import queue
import threading


def run_background(owner, work, finished):
    """Call finished(result, error) on the UI thread, including on failure."""
    if getattr(owner, "file_task_active", False):
        return False
    owner.file_task_active = True
    results = queue.Queue()

    def worker():
        try:
            results.put((work(), None))
        except Exception as error:
            results.put((None, error))

    def poll():
        try:
            result, error = results.get_nowait()
        except queue.Empty:
            owner.after(50, poll)
            return
        owner.file_task_active = False
        finished(result, error)

    try:
        threading.Thread(target=worker, daemon=True).start()
        owner.after(50, poll)
    except Exception:
        owner.file_task_active = False
        raise
    return True
