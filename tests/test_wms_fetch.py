import unittest
from io import BytesIO
from unittest.mock import MagicMock, patch

from PIL import Image

from simple_dwd_weatherforecast import dwdmap

URL = f"{dwdmap.WMS_URL}?service=WMS&request=GetMap"

SERVICE_EXCEPTION = (
    b'<?xml version="1.0" encoding="UTF-8"?><ServiceExceptionReport version="1.3.0" '
    b'xmlns="http://www.opengis.net/ogc">   <ServiceException code="{code}" '
    b'locator="{locator}">\n      {text}\n</ServiceException></ServiceExceptionReport>'
)


def _png() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (2, 2), (1, 2, 3)).save(buf, format="PNG")
    return buf.getvalue()


def _response(status=200, content_type="image/png", content=b"", location=None):
    response = MagicMock()
    response.status_code = status
    response.is_redirect = location is not None
    response.headers = {"content-type": content_type}
    if location is not None:
        response.headers["location"] = location
    response.content = content
    return response


def _service_exception(code: str, locator: str, text: str) -> bytes:
    return (
        SERVICE_EXCEPTION.replace(b"{code}", code.encode())
        .replace(b"{locator}", locator.encode())
        .replace(b"{text}", text.encode())
    )


@patch("simple_dwd_weatherforecast.dwdmap._get_session")
class FetchWmsImageTestCase(unittest.TestCase):
    def test_returns_image(self, get_session):
        session = get_session.return_value
        session.get.return_value = _response(content=_png())

        image = dwdmap.fetch_wms_image(URL)

        self.assertEqual(image.size, (2, 2))
        session.get.assert_called_once_with(
            URL, timeout=dwdmap.WMS_TIMEOUT, allow_redirects=False
        )

    def test_does_not_follow_or_repeat_redirect(self, get_session):
        session = get_session.return_value
        location = "https://brz-maps.dwd.de/geoserver/x"
        session.get.return_value = _response(status=302, location=location)

        with self.assertRaises(dwdmap.WMSRedirectError) as ctx:
            dwdmap.fetch_wms_image(URL)

        self.assertIsInstance(ctx.exception, ConnectionError)
        self.assertEqual(ctx.exception.location, location)
        session.get.assert_called_once_with(
            URL, timeout=dwdmap.WMS_TIMEOUT, allow_redirects=False
        )

    def test_redirect_without_location_header(self, get_session):
        # maps.dwd.de answers blocked requests like this, see issue #332 of dwd_weather
        body = (
            b'<html><head><title>302 Found</title></head><body><h1>Found</h1>'
            b'<p>The document has moved <a href="https://brz-maps.dwd.de/geoserver/'
            b'dwd/wms?service=WMS&amp;request=GetMap">here</a>.</p></body></html>'
        )
        get_session.return_value.get.return_value = _response(
            status=302, content_type="text/html; charset=iso-8859-1", content=body
        )

        with self.assertRaises(dwdmap.WMSRedirectError) as ctx:
            dwdmap.fetch_wms_image(URL)

        self.assertEqual(
            ctx.exception.location,
            "https://brz-maps.dwd.de/geoserver/dwd/wms?service=WMS&request=GetMap",
        )
        self.assertEqual(ctx.exception.status_code, 302)

    def test_redirect_without_any_target(self, get_session):
        get_session.return_value.get.return_value = _response(
            status=307, content_type="text/html"
        )

        with self.assertRaises(dwdmap.WMSRedirectError) as ctx:
            dwdmap.fetch_wms_image(URL)

        self.assertEqual(ctx.exception.location, "")
        self.assertEqual(ctx.exception.status_code, 307)
        self.assertIn("(HTTP 307) to an unknown location", str(ctx.exception))

    def test_redirect_error_without_status_code(self, get_session):
        # Callers that create the error themselves may leave the status out
        error = dwdmap.WMSRedirectError(URL, "https://brz-maps.dwd.de/x")

        self.assertIsNone(error.status_code)
        self.assertIn("redirected the request to https://brz-maps.dwd.de/x", str(error))

    def test_raises_connection_error_for_http_error(self, get_session):
        get_session.return_value.get.return_value = _response(
            status=503, content_type="text/html"
        )

        with self.assertRaises(ConnectionError):
            dwdmap.fetch_wms_image(URL)

    def test_raises_service_exception_with_code(self, get_session):
        get_session.return_value.get.return_value = _response(
            content_type="text/xml;charset=UTF-8",
            content=_service_exception(
                "InvalidDimensionValue",
                "time",
                "Could not find a match for &apos;time&apos; value",
            ),
        )

        with self.assertRaises(dwdmap.WMSServiceException) as ctx:
            dwdmap.fetch_wms_image(URL)

        self.assertEqual(
            ctx.exception.code, dwdmap.WMSServiceException.INVALID_DIMENSION_VALUE
        )
        self.assertIn("Could not find a match", ctx.exception.message)
        # Callers that handled an unexpected content type keep working
        self.assertIsInstance(ctx.exception, TypeError)

    def test_raises_service_exception_for_unknown_layer(self, get_session):
        get_session.return_value.get.return_value = _response(
            content_type="text/xml;charset=UTF-8",
            content=_service_exception(
                "LayerNotDefined", "layers", "Could not find layer dwd:Foo"
            ),
        )

        with self.assertRaises(dwdmap.WMSServiceException) as ctx:
            dwdmap.fetch_wms_image(URL)

        self.assertEqual(
            ctx.exception.code, dwdmap.WMSServiceException.LAYER_NOT_DEFINED
        )

    def test_raises_type_error_for_other_content(self, get_session):
        get_session.return_value.get.return_value = _response(
            content_type="text/html", content=b"<html></html>"
        )

        with self.assertRaises(TypeError) as ctx:
            dwdmap.fetch_wms_image(URL)

        self.assertNotIsInstance(ctx.exception, dwdmap.WMSServiceException)

    def test_raises_runtime_error_for_broken_image(self, get_session):
        get_session.return_value.get.return_value = _response(content=b"not a png")

        with self.assertRaises(RuntimeError):
            dwdmap.fetch_wms_image(URL)


class SessionTestCase(unittest.TestCase):
    def test_session_is_shared_and_identifies_itself(self):
        with patch.object(dwdmap, "_session", None):
            first = dwdmap._get_session()
            second = dwdmap._get_session()

        self.assertIs(first, second)
        self.assertEqual(first.headers["User-Agent"], dwdmap.USER_AGENT)


class GetMapTestCase(unittest.TestCase):
    @patch("simple_dwd_weatherforecast.dwdmap.fetch_wms_image")
    def test_get_map_uses_fetch_wms_image(self, fetch):
        fetch.return_value = Image.new("RGB", (52, 58))

        image = dwdmap.get_map(
            4.4,
            46.4,
            16.1,
            55.6,
            [dwdmap.WeatherMapType.WARNUNGEN_GEMEINDEN],
            [dwdmap.WeatherBackgroundMapType.BUNDESLAENDER],
            52,
            58,
        )

        self.assertEqual(image.size, (52, 58))
        url = fetch.call_args.args[0]
        self.assertTrue(url.startswith(dwdmap.WMS_URL))
        self.assertIn("layers=dwd:Warnungen_Gemeinden,dwd:Warngebiete_Bundeslaender", url)


if __name__ == "__main__":
    unittest.main()
