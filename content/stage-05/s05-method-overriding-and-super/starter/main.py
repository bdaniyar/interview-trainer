class Formatter:
    def format(self, text):
        return f"message: {text}"

class UrgentFormatter(Formatter):
    def format(self, text):
        return f"urgent {super().format(text)}"

print(UrgentFormatter().format("saved"))
