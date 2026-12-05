from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic_extra_types.color import Color

from ..models.frameoverlay import FrameOverlay


class GroupUiSettings(BaseModel):
    """Personalize the booth's UI."""

    model_config = ConfigDict(title="Personalize the User Interface")

    FRONTPAGE_TITLE: str = Field(
        default="",
        description="Event title shown big on the first screen, for example 'MIS XV LUCIA♥' or 'Boda de Ana y Luis'. Leave empty to show the frontpage text (below) instead.",
    )

    FRONTPAGE_SHOW_DATE: bool = Field(
        default=True,
        description="Show today's date (dd/mm/yyyy) below the event title.",
    )

    EVENT_DATE: str = Field(
        default="",
        description="Date of the event as written on the first screen, the pictures and the event folder name, for example '5/12/26'. Leave empty to use today's date.",
    )

    FRAME_DESIGN: str = Field(
        default="noche",
        description="Look of the frame of the pictures: noche, oro, blanco, rosa, esmeralda or fiesta. The frames are redrawn when it changes.",
    )

    PRINTER_NAME: str = Field(
        default="",
        description="Name of the Windows printer used to print the pictures (as shown in Windows 'Printers & scanners'). Leave empty for the default printer.",
    )

    PRINT_MAX_SHEETS: int = Field(
        default=0,
        ge=0,
        description="Maximum number of sheets to print in this event (paper and ink cost money). 0 = no limit.",
    )

    EVENTS_DIRECTORY: str = Field(
        default="",
        description="Folder where one folder per event is created ('<phrase> <date>', with the subfolders 'Originales' and 'Con marco'). Leave empty for Documents/Fotos Espejo.",
    )

    STRIP_TEXT: str = Field(
        default="",
        description="Text printed on the photo strip ('Tira 2 fotos'). Leave empty to use the event title. The strip follows the text automatically when the configuration is saved.",
    )

    COUNTDOWN_NUMBERS_SECONDS: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Numbers are shown only for the last seconds of the countdown. Before that the phrases below are displayed.",
    )

    COUNTDOWN_PHRASES_FIRST: list[str] = Field(
        default=["¡Preparate!", "¡Mirá a la cámara!", "¡Sonreí!", "¡Mostrá tu mejor pose!"],
        description="Phrases shown (one after the other) during the countdown before the first photo, until the numbers start.",
    )

    COUNTDOWN_PHRASES_NEXT: list[str] = Field(
        default=["¡Posá para la siguiente fotografía!", "¡Cambiá de pose!", "¡Otra más, con tu mejor sonrisa!", "¡Ya casi!"],
        description="Phrases shown during the countdown before the second and following photos (strips and collages).",
    )

    PRIMARY_COLOR: Color = Field(
        default=Color("#196cb0"),
        description="Primary color (e.g. buttons, title bar).",
    )

    SECONDARY_COLOR: Color = Field(
        default=Color("#4283b8"),
        description="Secondary color (countdown, accents).",
    )

    theme: Literal["system", "light", "dark"] = Field(
        default="system",
        description="Specify the theme for the app. Set to system for automatic switching based on system/browser settings or force the light/dark theme.",
    )

    show_gallery_on_frontpage: bool = Field(
        default=True,
        description="Show button to gallery on frontpage.",
    )
    show_admin_on_frontpage: bool = Field(
        default=True,
        description="Show button to admin center, usually only during setup.",
    )
    admin_button_invisible: bool = Field(
        default=False,
        description="If button is shown, it can still be rendered invisible. If enabled, the button is 100% transparent and 5 clicks each within 500ms are required to access the admin login.",
    )

    show_frontpage_timeout: int = Field(
        default=5,
        ge=1,
        description="Idle timeout in minutes after which the app switches to the frontpage again.",
    )
    enable_automatic_slideshow: bool = Field(
        default=True,
        description="Enable a random slideshow after some time without any user interaction.",
    )
    show_automatic_slideshow_timeout: int = Field(
        default=300,
        ge=30,
        description="Timeout in seconds after which the slideshow starts.",
    )

    enable_livestream_when_idle: bool = Field(
        default=True,
        description="When idle, the cameras livestream is displayed permanently.",
    )
    enable_livestream_when_active: bool = Field(
        default=True,
        description="When countdown or capture is active, the cameras livestream is displayed.",
    )
    livestream_mirror_effect: bool = Field(
        default=True,
        description="Flip livestream horizontally to create a mirror effect feeling more natural to users.",
    )
    livestream_blurredbackground: bool = Field(
        default=True,
        description="Display the livestream blurred in the background of the actual livestream covering the full screen. This might look nice if the livestream resolution does not match the screen's aspect ratio. Check cpu usage on low power devices.",
    )
    livestream_blurredbackground_high_framerate: bool = Field(
        default=False,
        description="To save CPU, the blurred refreshs only every 300ms/3.3fps. If the app runs on a beefy computer, you can enable the higher framerate refreshing every 50ms/20fps.",
        json_schema_extra={"computeIntense": True},
    )

    livestream_frameoverlay: FrameOverlay = Field(
        title="Livestream Frame Overlay",
        description="test",
        default=FrameOverlay(
            enable=True,
            image=Path("userdata/demoassets/frames/frame_image_photobooth-app.png"),
            mirror_effect=True,
        ),
    )

    FRONTPAGE_TEXT: str = Field(
        default='<div class="fixed-center text-h2 text-weight-bold text-center text-white" style="text-shadow: 4px 4px 4px #666;">Hey!<br>Let\'s take some pictures! <br>📷</div>',
        description="Text/HTML displayed on frontpage. Use {date} for today's date (dd/mm/yyyy).",
    )

    TAKEPIC_MSG_TIME: float = Field(
        default=0.5,
        description="Offset in seconds, the smile-icon shall be shown.",
    )
    TAKEPIC_MSG_TEXT: str = Field(
        default="😃",
        description="Message to display at the end of the capture countdown.",
    )

    AUTOCLOSE_NEW_ITEM_ARRIVED: int = Field(
        default=30,
        description="Timeout in seconds a new item popup closes automatically.",
    )

    GALLERY_EMPTY_MSG: str = Field(
        default='<div class="fixed-center text-h2 text-weight-bold text-center text-white" style="text-shadow: 4px 4px 4px #666;">Empty, Zero, Nada! 🤷‍♂️<br>Let\'s take some pictures! <br>📷💕</div>',
        description="Message displayed if gallery is empty.",
    )
    gallery_show_qrcode: bool = Field(
        default=True,
        description="Show QR code in gallery. If shareservice is enabled the URL is automatically generated, if not go to share config and provide URL.",
    )
    qrcode_text_above: str = Field(
        default="👋 Download your photo!",
        description="Display text above the QR code.",
    )
    qrcode_text_below: str = Field(
        default="Scan above code with your phone.",
        description="Display text below the QR code.",
    )
    qrcode_link_codes: bool = Field(
        default=False,
        description="Clickable link is added to the QR code itself. This can be helpful for testing but should be disabled on a production system to avoid users escape out of the app.",
    )

    gallery_show_filter: bool = Field(
        default=True,
        description="Show filter provided by plugins. Pilgram2 filter are included in the app. See documentation to extend and build your own plugin.",
    )
    gallery_show_download: bool = Field(
        default=True,
        description="Show a download button in gallery.",
    )
    gallery_show_delete: bool = Field(
        default=True,
        description="Show a delete button in gallery.",
    )
    gallery_show_shareprint: bool = Field(
        default=True,
        description="Show the share/print buttons in gallery.",
    )
    itempresenter_show_trigger_last_action_again: bool = Field(
        default=True,
        description="Show a button to directly trigger the last action again in the presenter after a capture has been taken.",
    )
