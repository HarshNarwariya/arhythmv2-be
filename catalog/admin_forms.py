from __future__ import annotations

from django import forms
from django.contrib.admin.widgets import FilteredSelectMultiple
from django.core.exceptions import ValidationError
from django.conf import settings

from catalog import models
from catalog.uploads import (
    mp3_duration_seconds,
    safe_media_filename,
    upload_mp3,
    upload_square_thumbnails,
    validate_image_upload,
    validate_mp3_upload,
)


class ImageUploadModelForm(forms.ModelForm):
    image_file = forms.ImageField(
        required=False,
        label="Upload image (1:1, JPG/PNG, min 300×300)",
    )

    image_path_prefix: str = ""
    image_filename_suffix: str = ".png"
    image_commit_label: str = "Upload image"

    def clean_image_file(self):
        image_file = self.cleaned_data.get("image_file")
        if not image_file:
            return image_file
        validate_image_upload(image_file, max_bytes=settings.CATALOG_IMAGE_MAX_BYTES)
        return image_file

    def clean(self):
        cleaned = super().clean()
        if not self.instance.pk and not cleaned.get("image_file"):
            raise ValidationError({"image_file": "Image is required when creating this item."})
        return cleaned

    def _image_filename(self, instance) -> str:
        raise NotImplementedError

    def _apply_image_upload(self, instance):
        image_file = self.cleaned_data.get("image_file")
        if not image_file:
            return
        image = validate_image_upload(image_file, max_bytes=settings.CATALOG_IMAGE_MAX_BYTES)
        filename = safe_media_filename(
            self._image_filename(instance),
            suffix=self.image_filename_suffix,
        )
        path_300, path_1200 = upload_square_thumbnails(
            image=image,
            path_prefix=self.image_path_prefix,
            filename=filename,
            commit_label=f"{self.image_commit_label}: {filename}",
        )
        instance.thumbnail_300 = path_300
        instance.thumbnail_1200 = path_1200


class ActorAdminForm(ImageUploadModelForm):
    image_path_prefix = "actor-images"
    image_commit_label = "Upload actor image"

    class Meta:
        model = models.Actor
        fields = ["name"]

    def _image_filename(self, instance) -> str:
        return instance.name


class ArtistAdminForm(ImageUploadModelForm):
    image_path_prefix = "artist-images"
    image_commit_label = "Upload artist image"

    class Meta:
        model = models.Artist
        fields = ["name"]

    def _image_filename(self, instance) -> str:
        return instance.name


class AlbumAdminForm(ImageUploadModelForm):
    image_path_prefix = "album-images"
    image_commit_label = "Upload album cover"

    actors = forms.ModelMultipleChoiceField(
        queryset=models.Actor.objects.all(),
        required=False,
        widget=FilteredSelectMultiple(verbose_name="Actors", is_stacked=False),
    )

    class Meta:
        model = models.Album
        fields = ["code", "title", "year", "actors"]

    def _image_filename(self, instance) -> str:
        return f"{instance.code} - {instance.title} ({instance.year})"

    def save(self, commit=True):
        instance = super().save(commit=False)
        self._apply_image_upload(instance)
        if commit:
            instance.save()
            self.save_m2m()
        return instance


class SongAdminForm(forms.ModelForm):
    mp3_file = forms.FileField(
        required=False,
        label="Upload MP3",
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

    def clean_mp3_file(self):
        mp3_file = self.cleaned_data.get("mp3_file")
        if not mp3_file:
            return mp3_file
        validate_mp3_upload(mp3_file, max_bytes=settings.CATALOG_AUDIO_MAX_BYTES)
        return mp3_file

    def clean(self):
        cleaned = super().clean()
        if not self.instance.pk and not cleaned.get("mp3_file"):
            raise ValidationError({"mp3_file": "MP3 is required when creating a song."})
        album = cleaned.get("album")
        if cleaned.get("mp3_file") and not album:
            raise ValidationError({"album": "Select an album before uploading the MP3."})
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.pk:
            instance.count = instance.count or 0
            instance.liked_count = instance.liked_count or 0
            if not instance.lyrics:
                instance.lyrics = ""

        mp3_file = self.cleaned_data.get("mp3_file")
        if mp3_file:
            content = validate_mp3_upload(mp3_file, max_bytes=settings.CATALOG_AUDIO_MAX_BYTES)
            if not instance.album_id and not instance.album:
                raise ValidationError("Album is required to store the audio file.")
            album_code = instance.album.code
            storage_name = safe_media_filename(
                f"{album_code} - {instance.original_name}",
                suffix=".mp3",
            )
            relative_path = f"songs-file/{storage_name}"
            instance.url = upload_mp3(
                content=content,
                relative_path=relative_path,
                commit_label=f"Upload {storage_name}",
            )
            instance.title = storage_name
            duration = mp3_duration_seconds(content)
            if duration is not None:
                instance.duration = duration

        if commit:
            instance.save()
            self.save_m2m()
        return instance


def attach_image_save(form_class: type[ImageUploadModelForm]):
    """Wire image upload into simple actor/artist forms (no extra M2M)."""

    original_save = form_class.save

    def save(self, commit=True):
        instance = original_save(self, commit=False)
        self._apply_image_upload(instance)
        if commit:
            instance.save()
            self.save_m2m()
        return instance

    form_class.save = save  # type: ignore[method-assign]
    return form_class


ActorAdminForm = attach_image_save(ActorAdminForm)
ArtistAdminForm = attach_image_save(ArtistAdminForm)