import ipaddress
import socket
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit
from urllib.request import HTTPSHandler
from http.client import HTTPSConnection
from urllib.request import ProxyHandler
from http.client import HTTPConnection
from urllib.request import HTTPHandler

class NoRedirectHandler(HTTPRedirectHandler):
    # Resping redirectionarile HTTP automate
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None



class ValidatedIPHTTPConnection(HTTPConnection):
    # Retin adresa IP validata pentru conexiunea HTTP
    def __init__(self, host, validated_ip, **kwargs):
        super().__init__(host, **kwargs)
        self.validated_ip = validated_ip

    # Stabilesc conexiunea TCP folosind IP-ul validat
    def connect(self):
        # Creez conexiunea TCP catre IP-ul verificat
        self.sock = self._create_connection(
            (self.validated_ip, self.port),
            self.timeout,
            self.source_address,
        )



class ValidatedIPHTTPHandler(HTTPHandler):
    # Retin adresa IP validata pentru conexiunea HTTP
    def __init__(self, validated_ip):
        super().__init__()
        self.validated_ip = validated_ip

    # Deschid conexiunea HTTP folosind clasa personalizata
    def http_open(self, req):
        # Creez o functie care transmite IP-ul validat
        def connection_factory(host, **kwargs):
            return ValidatedIPHTTPConnection(
                host,
                validated_ip=self.validated_ip,
                **kwargs,
            )

        # Folosesc mecanismul standard pentru cererea HTTP
        return self.do_open(
            connection_factory,
            req,
        )


class ValidatedIPHTTPSConnection(HTTPSConnection):
    # Retin adresa IP validata pentru conexiunea TCP
    def __init__(self, host, validated_ip, **kwargs):
        super().__init__(host, **kwargs)
        self.validated_ip = validated_ip

    # Stabilesc conexiunea HTTPS folosind IP-ul validat
    def connect(self):
        # Creez conexiunea TCP catre IP-ul validat
        self.sock = self._create_connection(
            (self.validated_ip, self.port),
            self.timeout,
            self.source_address,
        )

        # Pastrez domeniul original pentru verificarea TLS
        self.sock = self._context.wrap_socket(
            self.sock,
            server_hostname=self.host,
        )


class ValidatedIPHTTPSHandler(HTTPSHandler):
    # Retin adresa IP validata pentru conexiunea HTTPS
    def __init__(self, validated_ip):
        super().__init__()
        self.validated_ip = validated_ip

    # Deschid conexiunea HTTPS folosind clasa personalizata
    def https_open(self, req):
        # Creez o functie care transmite IP-ul validat
        def connection_factory(host, **kwargs):
            return ValidatedIPHTTPSConnection(
                host,
                validated_ip=self.validated_ip,
                **kwargs,
            )

        # Folosesc mecanismul standard pentru cererea HTTPS
        return self.do_open(
            connection_factory,
            req,
            context=self._context,
            check_hostname=self._check_hostname,
        )
    
def fetch_webpage(url, timeout=10, max_bytes=2 * 1024 * 1024):

    # Analizez structura URL-ului primit
    parsed_url = urlsplit(url)

    # Verific daca protocolul este HTTP sau HTTPS
    if parsed_url.scheme.lower() not in ("http", "https"):
        raise ValueError(
            f"Unsupported URL scheme: {parsed_url.scheme}"
        )

    # Verific existenta unui domeniu in URL
    if not parsed_url.hostname:
        raise ValueError(
            "URL must contain a valid hostname"
        )

    
    # Extrag hostname-ul din URL
    hostname = parsed_url.hostname

    # Initializez adresa IP care va fi folosita la conectare
    validated_ip = None

    # Verific daca hostname-ul reprezinta o adresa IP
    try:
        ip_address = ipaddress.ip_address(hostname)
    except ValueError:
        # Continui daca hostname-ul nu este un IP literal
        ip_address = None

    # Resping adresele IP care nu sunt publice
    if ip_address is not None and not ip_address.is_global:
        raise ValueError(
            f"Non-public IP address is not allowed: {hostname}"
        )

    # Retin adresa daca URL-ul contine un IP public
    if ip_address is not None:
        validated_ip = str(ip_address)

    
    # Verific adresele IP asociate domeniului
    if ip_address is None:
        # Obtin adresele IPv4 si IPv6 prin DNS
        addresses = socket.getaddrinfo(
            hostname,
            parsed_url.port or (
                443 if parsed_url.scheme == "https" else 80
            ),
            type=socket.SOCK_STREAM,
        )

        # Verific daca DNS a returnat cel putin o adresa IP
        if not addresses:
            raise ValueError(
                f"No IP addresses found for hostname: {hostname}"
            )

        # Analizez fiecare adresa IP returnata
        for address in addresses:
            resolved_ip = address[4][0]
            resolved_address = ipaddress.ip_address(resolved_ip)

            # Resping domeniul daca identific un IP nepublic
            if not resolved_address.is_global:
                raise ValueError(
                    f"Hostname resolves to a non-public IP: {resolved_ip}"
                )

            # Retin prima adresa IP publica identificata
            if validated_ip is None:
                validated_ip = resolved_ip

    # Pregatesc cererea HTTP catre pagina web
    request = Request(
        url,
        headers={
            "User-Agent": "UKVATDiscoveryResearch/1.0"
        },
    )

    
    
    
    
    # Creez un mecanism HTTP fara proxy-uri automate
    if parsed_url.scheme.lower() == "https":
        # Folosesc handlerul HTTPS cu adresa IP validata
        opener = build_opener(
            ProxyHandler({}),
            NoRedirectHandler(),
            ValidatedIPHTTPSHandler(validated_ip),
        )
    else:
        # Folosesc handlerul HTTP cu adresa IP validata
        opener = build_opener(
            ProxyHandler({}),
            NoRedirectHandler(),
            ValidatedIPHTTPHandler(validated_ip),
        )

    # Trimit cererea folosind mecanismul personalizat
    with opener.open(request, timeout=timeout) as response:

        # Identific tipul continutului primit
        content_type = response.headers.get_content_type()

        # Verific daca raspunsul contine HTML
        if content_type != "text/html":
            raise ValueError(
                f"Unsupported content type: {content_type}"
            )

        # Citesc cel mult un byte peste limita permisa
        content = response.read(max_bytes + 1)

        # Verific daca raspunsul depaseste limita
        if len(content) > max_bytes:
            raise ValueError(
                "HTTP response exceeds maximum allowed size"
            )

        # Identific codificarea caracterelor
        charset = response.headers.get_content_charset()

        # Folosesc UTF-8 daca serverul nu declara codificarea
        if charset is None:
            charset = "utf-8"

        # Convertesc continutul din bytes in text
        html = content.decode(charset, errors="replace")

    # Returnez continutul HTML
    return html