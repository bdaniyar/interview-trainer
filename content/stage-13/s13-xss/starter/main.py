from html import escape
from html.parser import HTMLParser

class Paragraph(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.text = []
    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
    def handle_data(self, value):
        self.text.append(value)

comment = "Практика: 3 < 5 и 7 > 4"
page = "<p>" + escape(comment) + "</p>"
parsed = Paragraph()
parsed.feed(page)
assert parsed.tags == ["p"]
assert parsed.text == [comment]
print(parsed.text[0])
