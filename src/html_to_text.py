import re
from html.parser import HTMLParser


class HTMLTextExtractor(HTMLParser):

    def __init__(self):
        super().__init__()
        self.parts = []
        self.ignored_tags = []

    def handle_starttag(self, tag, attrs):
        # Identific elementele al caror continut trebuie ignorat
        if tag in ("script", "style"):
            self.ignored_tags.append(tag)
            return

        # Ignor elementele din zonele excluse
        if self.ignored_tags:
            return

        # Separ sectiunile HTML prin doua linii noi
        if tag == "section":
            self.parts.append("\n__SECTION_BOUNDARY__\n")

        # Separ elementele HTML obisnuite printr-o linie noua
        elif tag in (
            "p", "div", "h1", "h2", "h3",
            "h4", "h5", "h6", "li", "br"
        ):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        # Identific sfarsitul zonelor excluse
        if self.ignored_tags:
            if tag == self.ignored_tags[-1]:
                self.ignored_tags.pop()
            return

        # Pastrez delimitarea dintre sectiunile HTML
        if tag == "section":
            self.parts.append("\n__SECTION_BOUNDARY__\n")

        # Pastrez separarea dintre elementele obisnuite
        elif tag in (
            "p", "div", "h1", "h2", "h3",
            "h4", "h5", "h6", "li"
        ):
            self.parts.append("\n")

    def handle_data(self, data):
        # Ignor textul din elementele JavaScript si CSS
        if self.ignored_tags:
            return

        # Pastrez continutul text relevant
        self.parts.append(data)



def html_to_text(html):
    # Creez parserul pentru pagina HTML
    parser = HTMLTextExtractor()

    # Extrag textul din continutul HTML
    parser.feed(html)
    parser.close()

    # Pregatesc liniile extrase
    raw_lines = "".join(parser.parts).splitlines()

    # Construiesc rezultatul pastrand delimitarea sectiunilor
    lines = []

    for raw_line in raw_lines:
        line = raw_line.strip()

        if line == "__SECTION_BOUNDARY__":
            # Pastrez o linie goala la delimitarea sectiunilor
            if lines and lines[-1] != "":
                lines.append("")

        elif line:
            # Pastrez doar liniile care contin text
            lines.append(line)

    # Elimin liniile goale de la inceput si sfarsit
    while lines and lines[0] == "":
        lines.pop(0)

    while lines and lines[-1] == "":
        lines.pop()

    
    # Construiesc textul final
    result = "\n".join(lines)

    # Separ eticheta VAT de cuvantul Number
    result = re.sub(
        r"\bVAT(?=Number\s*:)",
        "VAT ",
        result,
        flags=re.IGNORECASE,
    )

    # Separ eticheta VAT Number de numarul propriu-zis
    result = re.sub(
        r"\b(VAT\s+Number\s*:)\s*(?=GB\d{9}\b)",
        r"\1 ",
        result,
        flags=re.IGNORECASE,
    )

    # Returnez textul normalizat
    return result