(function () {
  function initMp3Duration() {
    const inputElement = document.getElementById("id_mp3_file");
    const durationElement = document.getElementById("id_duration");

    if (!inputElement || !durationElement) {
      return;
    }

    let audioElement = inputElement.parentNode.querySelector("audio[data-mp3-preview]");
    if (!audioElement) {
      audioElement = document.createElement("audio");
      audioElement.controls = true;
      audioElement.setAttribute("data-mp3-preview", "1");
      inputElement.parentNode.insertBefore(audioElement, inputElement.nextSibling);
    }

    function setDurationFromAudio() {
      if (Number.isFinite(audioElement.duration) && audioElement.duration > 0) {
        durationElement.value = audioElement.duration;
      }
    }

    inputElement.addEventListener("change", function () {
      const file = inputElement.files && inputElement.files[0];
      if (!file) {
        return;
      }
      if (audioElement.src && audioElement.src.startsWith("blob:")) {
        URL.revokeObjectURL(audioElement.src);
      }
      audioElement.src = URL.createObjectURL(file);
      audioElement.load();
    });

    audioElement.addEventListener("loadedmetadata", setDurationFromAudio);
    audioElement.addEventListener("durationchange", setDurationFromAudio);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initMp3Duration);
  } else {
    initMp3Duration();
  }
})();