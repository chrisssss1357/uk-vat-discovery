import unittest
import socket
import io
from fetch_webpage import ValidatedIPHTTPHandler
from fetch_webpage import ValidatedIPHTTPConnection
from fetch_webpage import ValidatedIPHTTPSConnection
from fetch_webpage import ValidatedIPHTTPSHandler
from unittest.mock import patch, MagicMock
from urllib.error import HTTPError
from urllib.request import Request
from urllib.request import ProxyHandler

from fetch_webpage import fetch_webpage, NoRedirectHandler


class TestFetchWebpage(unittest.TestCase):

    @patch("fetch_webpage.build_opener")
    def test_successful_fetch(self, mock_build_opener):
        # Pregatesc un raspuns HTTP simulat
        html = (
            "<html><body>"
            "<h1>BEST WINDINGS LIMITED</h1>"
            "<p>VAT Number: GB638026737</p>"
            "</body></html>"
        )

        # Simulez continutul primit de la server
        mock_response = MagicMock()
        mock_response.read.return_value = html.encode("utf-8")
        mock_response.headers.get_content_type.return_value = "text/html"
        mock_response.headers.get_content_charset.return_value = "utf-8"
        mock_response.status = 200

        # Configurez contextul raspunsului HTTP
        mock_build_opener.return_value.open.return_value.__enter__.return_value = mock_response

        # Descarc pagina folosind raspunsul simulat
        result = fetch_webpage(
            "https://example.com/company"
        )

        # Verific obtinerea continutului HTML
        self.assertEqual(result, html)

    
    @patch("fetch_webpage.build_opener")
    def test_http_404_error(self, mock_build_opener):
        # Pregatesc o eroare HTTP 404 simulata
        from urllib.error import HTTPError

        error = HTTPError(
            url="https://example.com/missing",
            code=404,
            msg="Not Found",
            hdrs=None,
            fp=None,
        )

        # Configurez cererea pentru a genera eroarea
        mock_build_opener.return_value.open.side_effect = error

        # Verific propagarea erorii HTTP
        with self.assertRaises(HTTPError) as context:
            fetch_webpage(
                "https://example.com/missing"
            )

        # Verific pastrarea codului HTTP
        self.assertEqual(
            context.exception.code,
            404,
        )

    
    @patch("fetch_webpage.build_opener")
    def test_connection_timeout(self, mock_build_opener):
        # Pregatesc o eroare de timeout simulata
        import socket

        # Simulez depasirea timpului de asteptare
        mock_build_opener.return_value.open.side_effect = socket.timeout(
            "Connection timed out"
        )

        # Verific propagarea erorii de timeout
        with self.assertRaises(socket.timeout):
            fetch_webpage(
                "https://example.com/company",
                timeout=5,
            )

        # Verific transmiterea valorii timeout
        self.assertEqual(
            mock_build_opener.return_value.open.call_args.kwargs["timeout"],
            5,
        )

    
    @patch("fetch_webpage.build_opener")
    def test_response_size_limit(self, mock_build_opener):
        # Pregatesc un raspuns mai mare decat limita permisa
        large_content = b"A" * (2 * 1024 * 1024 + 1)

        # Simulez raspunsul HTTP
        mock_response = MagicMock()
        mock_response.read.return_value = large_content
        mock_response.headers.get_content_type.return_value = "text/html"
        mock_response.headers.get_content_charset.return_value = "utf-8"
        mock_response.status = 200

        # Configurez contextul raspunsului
        mock_build_opener.return_value.open.return_value.__enter__.return_value = mock_response

        # Verific respingerea unui raspuns prea mare
        with self.assertRaises(ValueError):
            fetch_webpage(
                "https://example.com/large-page"
            )

    
    @patch("fetch_webpage.build_opener")
    def test_response_exactly_at_size_limit(self, mock_build_opener):
        # Pregatesc un raspuns de exact 2 MB
        content = b"A" * (2 * 1024 * 1024)

        # Simulez raspunsul HTTP
        mock_response = MagicMock()
        mock_response.read.return_value = content
        mock_response.headers.get_content_type.return_value = "text/html"
        mock_response.headers.get_content_charset.return_value = "utf-8"
        mock_response.status = 200

        # Configurez contextul raspunsului
        mock_build_opener.return_value.open.return_value.__enter__.return_value = mock_response

        # Descarc pagina folosind raspunsul simulat
        result = fetch_webpage(
            "https://example.com/limit-page"
        )

        # Verific acceptarea continutului de exact 2 MB
        self.assertEqual(
            result,
            content.decode("utf-8"),
        )

        # Verific limitarea numarului de bytes solicitati
        mock_response.read.assert_called_once_with(
            2 * 1024 * 1024 + 1
        )

    
    @patch("fetch_webpage.build_opener")
    def test_reject_non_html_response(self, mock_build_opener):
        # Pregatesc un raspuns PDF simulat
        content = b"%PDF-1.7"

        # Simulez raspunsul HTTP
        mock_response = MagicMock()
        mock_response.read.return_value = content
        mock_response.headers.get_content_type.return_value = (
            "application/pdf"
        )
        mock_response.headers.get_content_charset.return_value = None
        mock_response.status = 200

        # Configurez contextul raspunsului
        mock_build_opener.return_value.open.return_value.__enter__.return_value = mock_response

        # Verific respingerea continutului care nu este HTML
        with self.assertRaises(ValueError):
            fetch_webpage(
                "https://example.com/document.pdf"
            )

    
    @patch("fetch_webpage.urlopen")
    def test_reject_unsupported_url_scheme(self, mock_urlopen):
        # Pregatesc un URL care foloseste protocolul file
        url = "file:///C:/Windows/system.ini"

        # Verific respingerea protocolului nepermis
        with self.assertRaises(ValueError):
            fetch_webpage(url)

        # Verific faptul ca nu trimit cererea
        mock_urlopen.assert_not_called()

    
    @patch("fetch_webpage.urlopen")
    def test_reject_url_without_hostname(self, mock_urlopen):
        # Pregatesc un URL HTTP fara hostname
        url = "https:///company"

        # Verific respingerea URL-ului incomplet
        with self.assertRaises(ValueError) as context:
            fetch_webpage(url)

        # Verific mesajul erorii
        self.assertEqual(
            str(context.exception),
            "URL must contain a valid hostname",
        )

        # Verific faptul ca nu trimit nicio cerere HTTP
        mock_urlopen.assert_not_called()

    
    @patch("fetch_webpage.urlopen")
    def test_reject_private_ip_addresses(self, mock_urlopen):
        # Pregatesc adrese IP care nu trebuie accesate
        urls = [
            "http://127.0.0.1/admin",
            "http://192.168.1.1/",
            "http://10.0.0.5/",
            "http://172.16.0.1/",
            "http://169.254.169.254/",
        ]

        # Verific respingerea fiecarei adrese
        for url in urls:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    fetch_webpage(url)

        # Verific faptul ca nu trimit cereri HTTP
        mock_urlopen.assert_not_called()

    
    @patch("fetch_webpage.urlopen")
    @patch("socket.getaddrinfo")
    def test_reject_hostname_resolving_to_private_ip(
        self, mock_getaddrinfo, mock_urlopen
    ):
        # Pregatesc un domeniu care se rezolva catre localhost
        url = "http://internal.example.com/"

        # Simulez raspunsul DNS cu o adresa loopback
        mock_getaddrinfo.return_value = [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("127.0.0.1", 80),
            )
        ]

        # Verific respingerea domeniului
        with self.assertRaises(ValueError):
            fetch_webpage(url)

        # Verific faptul ca nu trimit cererea HTTP
        mock_urlopen.assert_not_called()

    
    
    @patch("fetch_webpage.build_opener")
    def test_reject_http_redirect(self, mock_build_opener):
        # Pregatesc adresa catre care serverul incearca sa redirectioneze
        redirect_url = "http://127.0.0.1/admin"

        # Simulez un raspuns HTTP 302
        mock_build_opener.return_value.open.side_effect = HTTPError(
            url="https://example.com/company",
            code=302,
            msg="Found",
            hdrs={"Location": redirect_url},
            fp=None,
        )

        # Verific respingerea redirectionarii
        with self.assertRaises(HTTPError) as context:
            fetch_webpage("https://example.com/company")

        # Verific codul HTTP returnat
        self.assertEqual(context.exception.code, 302)

    @patch("fetch_webpage.build_opener")
    @patch("fetch_webpage.urlopen")
    def test_disable_automatic_redirects(
        self, mock_urlopen, mock_build_opener
    ):
        # Pregatesc un raspuns HTML valid
        mock_response = MagicMock()
        mock_response.read.return_value = b"<html>OK</html>"
        mock_response.headers.get_content_type.return_value = "text/html"
        mock_response.headers.get_content_charset.return_value = "utf-8"

        # Simulez utilizarea raspunsului intr-un context manager
        mock_build_opener.return_value.open.return_value.__enter__.return_value = (
            mock_response
        )

        # Apelez functia pentru un URL public
        result = fetch_webpage("https://example.com/company")

        # Verific utilizarea unui opener personalizat
        mock_build_opener.assert_called_once()

        # Verific faptul ca nu folosesc urlopen direct
        mock_urlopen.assert_not_called()

        # Verific continutul returnat
        self.assertEqual(result, "<html>OK</html>")

    
    def test_no_redirect_handler_rejects_redirect(self):
        # Creez handlerul care blocheaza redirectionarile
        handler = NoRedirectHandler()

        # Pregatesc o cerere HTTP catre o pagina publica
        request = Request("https://example.com/company")

        # Simulez o redirectionare catre o adresa IP privata
        redirect_request = handler.redirect_request(
            req=request,
            fp=None,
            code=302,
            msg="Found",
            headers={"Location": "http://127.0.0.1/admin"},
            newurl="http://127.0.0.1/admin",
        )

        # Verific faptul ca handlerul nu permite o noua cerere
        self.assertIsNone(redirect_request)

    
    @patch("fetch_webpage.build_opener")
    @patch("fetch_webpage.socket.getaddrinfo")
    def test_dns_check_does_not_pin_connection_ip(
        self, mock_getaddrinfo, mock_build_opener
    ):
        # Simulez rezolvarea initiala catre un IP public
        mock_getaddrinfo.return_value = [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("8.8.8.8", 443),
            )
        ]

        # Pregatesc un raspuns HTML simulat
        mock_response = MagicMock()
        mock_response.read.return_value = b"<html>OK</html>"
        mock_response.headers.get_content_type.return_value = "text/html"
        mock_response.headers.get_content_charset.return_value = "utf-8"

        # Configurez raspunsul HTTP simulat
        mock_build_opener.return_value.open.return_value.__enter__.return_value = (
            mock_response
        )

        # Apelez functia pentru un domeniu public
        fetch_webpage("https://example.com/company")

        # Verific daca cererea foloseste in continuare domeniul original
        request = mock_build_opener.return_value.open.call_args.args[0]
        self.assertEqual(
            request.full_url,
            "https://example.com/company",
        )

    
    @patch("fetch_webpage.build_opener")
    @patch("fetch_webpage.socket.getaddrinfo")
    def test_connection_uses_validated_ip(
        self, mock_getaddrinfo, mock_build_opener
    ):
        # Simulez rezolvarea DNS catre un IP public
        mock_getaddrinfo.return_value = [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("8.8.8.8", 443),
            )
        ]

        # Pregatesc un raspuns HTML valid
        mock_response = MagicMock()
        mock_response.read.return_value = b"<html>OK</html>"
        mock_response.headers.get_content_type.return_value = "text/html"
        mock_response.headers.get_content_charset.return_value = "utf-8"

        # Configurez raspunsul HTTP simulat
        mock_build_opener.return_value.open.return_value.__enter__.return_value = (
            mock_response
        )

        # Apelez functia pentru un domeniu public
        fetch_webpage("https://example.com/company")

        # Verific daca adresa IP validata este transmisa
        # mecanismului care creeaza conexiunea
        args, kwargs = mock_build_opener.call_args

        # Verific prezenta unui mecanism de fixare a IP-ului
        self.assertTrue(
            any(
                getattr(handler, "validated_ip", None) == "8.8.8.8"
                for handler in args
            ),
            "HTTP opener must receive the validated IP address",
        )

    
    def test_validated_ip_https_handler_stores_ip(self):
        # Creez handlerul HTTPS cu o adresa IP validata
        handler = ValidatedIPHTTPSHandler("8.8.8.8")

        # Verific daca handlerul retine adresa IP
        self.assertEqual(handler.validated_ip, "8.8.8.8")

    
    def test_validated_ip_https_connection_stores_host_and_ip(self):
        # Creez conexiunea HTTPS cu domeniul si IP-ul validat
        connection = ValidatedIPHTTPSConnection(
            host="example.com",
            validated_ip="8.8.8.8",
            timeout=5,
        )

        # Verific pastrarea domeniului original
        self.assertEqual(connection.host, "example.com")

        # Verific pastrarea adresei IP validate
        self.assertEqual(connection.validated_ip, "8.8.8.8")

        # Verific configurarea timeout-ului
        self.assertEqual(connection.timeout, 5)

    
    @patch("http.client.socket.create_connection")
    def test_https_connection_uses_validated_ip(self, mock_create_connection):
        # Pregatesc o conexiune TCP simulata
        mock_socket = MagicMock()
        mock_create_connection.return_value = mock_socket

        # Creez conexiunea HTTPS cu un IP validat
        connection = ValidatedIPHTTPSConnection(
            host="example.com",
            validated_ip="8.8.8.8",
            timeout=5,
        )

        # Simulez negocierea TLS pentru a evita o conexiune reala
        connection._context = MagicMock()
        connection._context.wrap_socket.return_value = MagicMock()

        # Incerc stabilirea conexiunii HTTPS
        connection.connect()

        # Verific daca TCP foloseste IP-ul validat
        mock_create_connection.assert_called_once_with(
            ("8.8.8.8", 443),
            5,
            None,
        )

        # Verific daca TLS pastreaza domeniul original
        self.assertEqual(
            connection._context.wrap_socket.call_args.kwargs["server_hostname"],
            "example.com",
        )

    
    @patch("fetch_webpage.ValidatedIPHTTPSConnection")
    def test_https_handler_uses_validated_connection(
        self, mock_connection_class
    ):
        # Creez handlerul HTTPS cu adresa IP validata
        handler = ValidatedIPHTTPSHandler("8.8.8.8")

        # Pregatesc o cerere HTTPS
        request = Request("https://example.com/company")

        # Simulez mecanismul de deschidere HTTPS
        with patch.object(handler, "do_open") as mock_do_open:
            handler.https_open(request)

            # Extrag clasa de conexiune transmisa catre do_open
            connection_factory = mock_do_open.call_args.args[0]

        # Creez o conexiune folosind factory-ul primit
        connection_factory("example.com", timeout=5)

        # Verific daca este utilizata conexiunea personalizata
        mock_connection_class.assert_called_once_with(
            "example.com",
            validated_ip="8.8.8.8",
            timeout=5,
        )

    
    @patch("fetch_webpage.build_opener")
    @patch("fetch_webpage.socket.getaddrinfo")
    def test_fetch_webpage_uses_validated_https_handler(
        self, mock_getaddrinfo, mock_build_opener
    ):
        # Simulez rezolvarea DNS catre un IP public
        mock_getaddrinfo.return_value = [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("8.8.8.8", 443),
            )
        ]

        # Pregatesc un raspuns HTML simulat
        mock_response = MagicMock()
        mock_response.read.return_value = b"<html>OK</html>"
        mock_response.headers.get_content_type.return_value = "text/html"
        mock_response.headers.get_content_charset.return_value = "utf-8"

        # Configurez raspunsul HTTP simulat
        mock_build_opener.return_value.open.return_value.__enter__.return_value = (
            mock_response
        )

        # Apelez functia pentru o pagina HTTPS
        fetch_webpage("https://example.com/company")

        # Extrag handler-ele transmise catre build_opener
        handlers = mock_build_opener.call_args.args

        # Caut handlerul HTTPS personalizat
        validated_handlers = [
            handler
            for handler in handlers
            if isinstance(handler, ValidatedIPHTTPSHandler)
        ]

        # Verific daca handlerul personalizat este utilizat
        self.assertEqual(len(validated_handlers), 1)

        # Verific daca handlerul primeste IP-ul validat
        self.assertEqual(
            validated_handlers[0].validated_ip,
            "8.8.8.8",
        )

    
    @patch("fetch_webpage.build_opener")
    @patch("fetch_webpage.socket.getaddrinfo")
    def test_reject_hostname_without_dns_addresses(
        self, mock_getaddrinfo, mock_build_opener
    ):
        # Simulez un raspuns DNS fara adrese IP
        mock_getaddrinfo.return_value = []

        # Verific respingerea domeniului fara adrese IP
        with self.assertRaises(ValueError) as context:
            fetch_webpage("https://example.com/company")

        # Verific mesajul de eroare
        self.assertIn(
            "No IP addresses found",
            str(context.exception),
        )

        # Verific daca cererea HTTP nu a fost initiata
        mock_build_opener.assert_not_called()

    
    @patch("fetch_webpage.build_opener")
    @patch("fetch_webpage.socket.getaddrinfo")
    def test_fetch_webpage_disables_environment_proxies(
        self, mock_getaddrinfo, mock_build_opener
    ):
        # Simulez rezolvarea DNS catre un IP public
        mock_getaddrinfo.return_value = [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("8.8.8.8", 443),
            )
        ]

        # Pregatesc un raspuns HTML simulat
        mock_response = MagicMock()
        mock_response.read.return_value = b"<html>OK</html>"
        mock_response.headers.get_content_type.return_value = "text/html"
        mock_response.headers.get_content_charset.return_value = "utf-8"

        # Configurez raspunsul HTTP simulat
        mock_build_opener.return_value.open.return_value.__enter__.return_value = (
            mock_response
        )

        # Apelez functia pentru o pagina HTTPS
        fetch_webpage("https://example.com/company")

        # Extrag handler-ele transmise catre build_opener
        handlers = mock_build_opener.call_args.args

        # Identific handler-ele pentru proxy
        proxy_handlers = [
            handler
            for handler in handlers
            if isinstance(handler, ProxyHandler)
        ]

        # Verific daca exista un handler proxy explicit
        self.assertEqual(len(proxy_handlers), 1)

        # Verific daca lista de proxy-uri este goala
        self.assertEqual(proxy_handlers[0].proxies, {})


    def test_validated_ip_http_connection_stores_host_and_ip(self):
        # Creez conexiunea HTTP cu domeniul si IP-ul validat
        connection = ValidatedIPHTTPConnection(
            host="example.com",
            validated_ip="8.8.8.8",
            timeout=5,
        )

        # Verific pastrarea domeniului original
        self.assertEqual(connection.host, "example.com")

        # Verific pastrarea adresei IP validate
        self.assertEqual(connection.validated_ip, "8.8.8.8")

        # Verific configurarea timeout-ului
        self.assertEqual(connection.timeout, 5)

    
    @patch("http.client.socket.create_connection")
    def test_http_connection_uses_validated_ip(self, mock_create_connection):
        # Pregatesc o conexiune TCP simulata
        mock_socket = MagicMock()
        mock_create_connection.return_value = mock_socket

        # Creez conexiunea HTTP cu un IP validat
        connection = ValidatedIPHTTPConnection(
            host="example.com",
            validated_ip="8.8.8.8",
            timeout=5,
        )

        # Incerc stabilirea conexiunii HTTP
        connection.connect()

        # Verific daca TCP foloseste adresa IP validata
        mock_create_connection.assert_called_once_with(
            ("8.8.8.8", 80),
            5,
            None,
        )

        # Verific daca domeniul original este pastrat
        self.assertEqual(connection.host, "example.com")

    
    @patch("http.client.socket.create_connection")
    def test_http_connection_preserves_host_header(self, mock_create_connection):
        # Pregatesc o conexiune TCP simulata
        mock_socket = MagicMock()
        mock_create_connection.return_value = mock_socket

        # Creez conexiunea HTTP cu IP-ul validat
        connection = ValidatedIPHTTPConnection(
            host="example.com",
            validated_ip="8.8.8.8",
            timeout=5,
        )

        # Trimit o cerere HTTP simulata
        connection.request("GET", "/company")

        # Extrag datele trimise prin conexiunea TCP
        sent_data = b"".join(
            call.args[0]
            for call in mock_socket.sendall.call_args_list
        )

        # Verific pastrarea domeniului in antetul Host
        self.assertIn(
            b"Host: example.com\r\n",
            sent_data,
        )

        # Verific utilizarea IP-ului validat pentru TCP
        mock_create_connection.assert_called_once_with(
            ("8.8.8.8", 80),
            5,
            None,
        )

    
    def test_validated_ip_http_handler_stores_ip(self):
        # Creez handlerul HTTP cu adresa IP validata
        handler = ValidatedIPHTTPHandler("8.8.8.8")

        # Verific daca handlerul retine adresa IP
        self.assertEqual(
            handler.validated_ip,
            "8.8.8.8",
        )

    
    @patch("fetch_webpage.ValidatedIPHTTPConnection")
    def test_http_handler_uses_validated_connection(
        self, mock_connection_class
    ):
        # Creez handlerul HTTP cu adresa IP validata
        handler = ValidatedIPHTTPHandler("8.8.8.8")

        # Pregatesc o cerere HTTP
        request = Request("http://example.com/company")

        # Simulez mecanismul de deschidere HTTP
        with patch.object(handler, "do_open") as mock_do_open:
            handler.http_open(request)

            # Extrag functia care creeaza conexiunea
            connection_factory = mock_do_open.call_args.args[0]

        # Creez o conexiune prin functia primita
        connection_factory("example.com", timeout=5)

        # Verific utilizarea conexiunii personalizate
        mock_connection_class.assert_called_once_with(
            "example.com",
            validated_ip="8.8.8.8",
            timeout=5,
        )

    
    @patch("fetch_webpage.build_opener")
    @patch("fetch_webpage.socket.getaddrinfo")
    def test_fetch_webpage_uses_validated_http_handler(
        self, mock_getaddrinfo, mock_build_opener
    ):
        # Simulez rezolvarea DNS catre un IP public
        mock_getaddrinfo.return_value = [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("8.8.8.8", 80),
            )
        ]

        # Pregatesc un raspuns HTML simulat
        mock_response = MagicMock()
        mock_response.read.return_value = b"<html>OK</html>"
        mock_response.headers.get_content_type.return_value = "text/html"
        mock_response.headers.get_content_charset.return_value = "utf-8"

        # Configurez raspunsul HTTP simulat
        mock_build_opener.return_value.open.return_value.__enter__.return_value = (
            mock_response
        )

        # Apelez functia pentru o pagina HTTP
        fetch_webpage("http://example.com/company")

        # Extrag handler-ele transmise catre build_opener
        handlers = mock_build_opener.call_args.args

        # Identific handler-ele HTTP personalizate
        validated_handlers = [
            handler
            for handler in handlers
            if isinstance(handler, ValidatedIPHTTPHandler)
        ]

        # Verific utilizarea unui singur handler personalizat
        self.assertEqual(len(validated_handlers), 1)

        # Verific transmiterea adresei IP validate
        self.assertEqual(
            validated_handlers[0].validated_ip,
            "8.8.8.8",
        )

    
    @patch("fetch_webpage.socket.getaddrinfo")
    @patch("http.client.socket.create_connection")
    def test_http_integration_with_mocked_socket(
        self, mock_create_connection, mock_getaddrinfo
    ):
        # Simulez rezolvarea DNS catre un IP public
        mock_getaddrinfo.return_value = [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("8.8.8.8", 80),
            )
        ]

        # Pregatesc un raspuns HTTP complet
        http_response = (
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Type: text/html; charset=utf-8\r\n"
            b"Content-Length: 15\r\n"
            b"Connection: close\r\n"
            b"\r\n"
            b"<html>OK</html>"
        )

        # Creez un socket simulat care returneaza raspunsul HTTP
        mock_socket = MagicMock()
        mock_socket.makefile.return_value = io.BytesIO(http_response)
        mock_create_connection.return_value = mock_socket

        # Apelez functia principala fara acces real la internet
        result = fetch_webpage("http://example.com/company")

        # Verific daca HTML-ul a fost extras corect
        self.assertEqual(result, "<html>OK</html>")

        # Verific daca TCP foloseste IP-ul validat
        mock_create_connection.assert_called_once_with(
            ("8.8.8.8", 80),
            10,
            None,
        )


if __name__ == "__main__":
    unittest.main()