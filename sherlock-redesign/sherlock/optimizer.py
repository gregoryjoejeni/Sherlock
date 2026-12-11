class Optimizer:
    def __init__(self,store): self.store=store
    def mode(self):
        s=self.store.all()
        return "automatic" if s["autoOptimize"] and s["automation_mode"]=="automatic" else "manual"
    def actions(self):
        return [
          ("Review startup apps","Open OS startup settings; user chooses what to disable."),
          ("Review storage","Open storage settings; Sherlock never deletes personal files."),
          ("Review battery","Open power settings; user chooses a power profile.")
        ]
