from io import BytesIO
from urllib.parse import quote

from django import forms
from django.contrib.admin.widgets import FilteredSelectMultiple
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from PIL import Image

from catalog import models
from catalog.storage import upload_file


def _require_upload(file_path: str, content: bytes, commit_message: str) -> None:
    if not upload_file(file_path, content, commit_message):
        raise ValidationError(
            f"Could not upload “{file_path}” to GitHub. "
            "Check CATALOG_GITHUB_TOKEN, repo name, branch, and permissions."
        )


def _upload_square_images(
    *,
    image_file,
    path_prefix: str,
    filename: str,
    instance,
) -> None:
    img = Image.open(image_file)
    width, height = img.size
    if width != height:
        raise ValidationError("The uploaded image must have a 1:1 aspect ratio.")

    paths: dict[int, str] = {}
    for width_px, height_px in ((300, 300), (1200, 1200)):
        resized = img.copy().resize((width_px, height_px), Image.Resampling.LANCZOS)
        buffer = BytesIO()
        resized.save(buffer, format="PNG")
        file_path = f"{path_prefix}/{width_px}x{height_px}/{filename}"
        _require_upload(
            file_path,
            buffer.getvalue(),
            f"Upload {filename} at size {width_px}x{height_px}",
        )
        paths[width_px] = quote(file_path)

    instance.thumbnail_300 = paths[300]
    instance.thumbnail_1200 = paths[1200]


class ActorAdminForm(forms.ModelForm):
    image_file = forms.FileField(
        required=False,
        label="Upload Image File (1:1 aspect ratio)",
        validators=[FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png"])],
    )

    class Meta:
        model = models.Actor
        fields = ["name"]

    def save(self, commit=True):
        instance = super().save(commit=False)
        image_file = self.cleaned_data.get("image_file")
        if image_file:
            _upload_square_images(
                image_file=image_file,
                path_prefix="actor-images",
                filename=f"{instance.name}.png",
                instance=instance,
            )
        if commit:
            instance.save()
        return instance


class ArtistAdminForm(forms.ModelForm):
    image_file = forms.FileField(
        required=False,
        label="Upload Image File (1:1 aspect ratio)",
        validators=[FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png"])],
    )

    class Meta:
        model = models.Artist
        fields = ["name"]

    def save(self, commit=True):
        instance = super().save(commit=False)
        image_file = self.cleaned_data.get("image_file")
        if image_file:
            _upload_square_images(
                image_file=image_file,
                path_prefix="artist-images",
                filename=f"{instance.name}.png",
                instance=instance,
            )
        if commit:
            instance.save()
        return instance


class AlbumAdminForm(forms.ModelForm):
    image_file = forms.FileField(
        required=False,
        label="Upload Image File (1:1 aspect ratio)",
        validators=[FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png"])],
    )

    actors = forms.ModelMultipleChoiceField(
        queryset=models.Actor.objects.all(),
        required=False,
        widget=FilteredSelectMultiple(verbose_name="Actors", is_stacked=False),
    )

    class Meta:
        model = models.Album
        fields = ["code", "title", "year", "actors"]

    def save(self, commit=True):
        instance = super().save(commit=False)
        image_file = self.cleaned_data.get("image_file")
        if image_file:
            filename = f"{instance.code} - {instance.title} ({instance.year}).png"
            _upload_square_images(
                image_file=image_file,
                path_prefix="album-images",
                filename=filename,
                instance=instance,
            )
        if commit:
            instance.save()
            self.save_m2m()
        return instance


class SongAdminForm(forms.ModelForm):
    mp3_file = forms.FileField(
        required=False,
        label="Upload MP3 File",
        validators=[FileExtensionValidator(allowed_extensions=["mp3"])],
    )

    artists = forms.ModelMultipleChoiceField(
        queryset=models.Artist.objects.all(),
        required=False,
        widget=FilteredSelectMultiple(verbose_name="Artists", is_stacked=False),
    )

    languages = forms.ModelMultipleChoiceField(
        queryset=models.Language.objects.all(),
        required=False,
        widget=FilteredSelectMultiple(verbose_name="Languages", is_stacked=False),
    )

    class Meta:
        model = models.Song
        fields = [
            "original_name",
            "album",
            "duration",
            "short_video_url",
            "artists",
            "languages",
        ]

    class Media:
        js = ("catalog/admin/js/mp3_duration.js",)

    def save(self, commit=True):
        instance = super().save(commit=False)

        if not instance.pk:
            if not instance.lyrics:
                instance.lyrics = ""
            instance.count = instance.count or 0
            instance.liked_count = instance.liked_count or 0

        mp3_file = self.cleaned_data.get("mp3_file")
        if mp3_file:
            if not instance.album_id and not instance.album:
                raise ValidationError("Select an album before uploading the MP3.")
            album_code = instance.album.code
            filename = f"{album_code} - {instance.original_name}.mp3"
            file_path = f"songs-file/{filename}"
            content = mp3_file.read()
            _require_upload(file_path, content, f"Upload {filename}")
            instance.url = quote(file_path)
            instance.title = filename

        if commit:
            instance.save()
            self.save_m2m()

        return instance