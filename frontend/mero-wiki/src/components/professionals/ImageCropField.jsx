import { useEffect, useRef, useState } from "react";
import Cropper from "react-easy-crop";
import { ImagePlus, X } from "lucide-react";

function cropImage(imageUrl, area) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => {
      const maxOutputSize = 1600;
      const scale = Math.min(1, maxOutputSize / Math.max(area.width, area.height));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(area.width * scale);
      canvas.height = Math.round(area.height * scale);
      const context = canvas.getContext("2d");
      if (!context) {
        reject(new Error("Your browser could not prepare this image."));
        return;
      }

      context.drawImage(
        image,
        area.x,
        area.y,
        area.width,
        area.height,
        0,
        0,
        canvas.width,
        canvas.height,
      );
      canvas.toBlob(
        (blob) => blob
          ? resolve(blob)
          : reject(new Error("Could not crop this image. Please try another photo.")),
        "image/jpeg",
        0.92,
      );
    };
    image.onerror = () => reject(new Error("Could not load this image. Please try another photo."));
    image.src = imageUrl;
  });
}

function ImageCropField({
  name,
  label,
  aspect,
  shape,
  currentImage,
  required = false,
  onCropped,
}) {
  const fileInputRef = useRef(null);
  const [sourceUrl, setSourceUrl] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [crop, setCrop] = useState({ x: 0, y: 0 });
  const [zoom, setZoom] = useState(1);
  const [cropArea, setCropArea] = useState(null);
  const [isOpen, setIsOpen] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!sourceUrl.startsWith("blob:")) return undefined;
    return () => URL.revokeObjectURL(sourceUrl);
  }, [sourceUrl]);

  useEffect(() => {
    if (!previewUrl.startsWith("blob:")) return undefined;
    return () => URL.revokeObjectURL(previewUrl);
  }, [previewUrl]);

  const handleFileChange = (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;

    setSelectedFile(file);
    setSourceUrl(URL.createObjectURL(file));
    setCrop({ x: 0, y: 0 });
    setZoom(1);
    setCropArea(null);
    setError("");
    setIsOpen(true);
  };

  const saveCrop = async () => {
    if (!selectedFile || !cropArea) return;
    setIsSaving(true);
    setError("");
    try {
      const blob = await cropImage(sourceUrl, cropArea);
      const fileName = `${selectedFile.name.replace(/\.[^.]+$/, "") || name}-cropped.jpg`;
      const croppedFile = new File([blob], fileName, {
        type: "image/jpeg",
        lastModified: Date.now(),
      });
      setPreviewUrl(URL.createObjectURL(blob));
      onCropped(name, croppedFile);
      setIsOpen(false);
    } catch (cropError) {
      setError(cropError.message);
    } finally {
      setIsSaving(false);
    }
  };

  const imageToPreview = previewUrl || currentImage;

  return (
    <div className="mt-2">
      <div className={`flex ${shape === "round" ? "justify-center" : ""}`}>
        {imageToPreview ? (
          <img
            src={imageToPreview}
            alt={`${label} preview`}
            className={shape === "round"
              ? "h-28 w-28 rounded-full border-4 border-white object-cover shadow-md"
              : "aspect-[3/1] w-full rounded-xl border border-slate-200 bg-slate-100 object-cover"}
          />
        ) : (
          <div className={shape === "round"
            ? "grid h-28 w-28 place-items-center rounded-full border-2 border-dashed border-slate-300 bg-slate-50 text-slate-400"
            : "grid aspect-[3/1] w-full place-items-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 text-slate-400"}
          >
            <ImagePlus size={shape === "round" ? 28 : 32} />
          </div>
        )}
      </div>

      <input
        ref={fileInputRef}
        type="file"
        accept="image/*"
        className="sr-only"
        onChange={handleFileChange}
        aria-label={`Choose ${label.toLowerCase()}`}
      />
      <button
        type="button"
        onClick={() => fileInputRef.current?.click()}
        className="mt-3 w-full rounded-lg border border-blue-200 px-4 py-2.5 text-sm font-semibold text-blue-700 transition hover:bg-blue-50"
      >
        {imageToPreview ? `Change and crop ${label.toLowerCase()}` : `Choose ${label.toLowerCase()}`}
      </button>
      {required && !imageToPreview && (
        <p className="mt-1 text-xs text-slate-500">Choose and crop an image to continue.</p>
      )}
      {error && !isOpen && <p role="alert" className="mt-2 text-sm text-rose-600">{error}</p>}

      {isOpen && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/70 p-4"
          role="dialog"
          aria-modal="true"
          aria-label={`Crop ${label.toLowerCase()}`}
        >
          <section className="w-full max-w-xl overflow-hidden rounded-2xl bg-white shadow-2xl">
            <header className="flex items-start justify-between px-5 py-4">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Adjust {label.toLowerCase()}</h2>
                <p className="mt-1 text-sm text-slate-500">
                  Drag the photo to choose what appears, then adjust the zoom.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                aria-label="Cancel crop"
                className="rounded-full p-2 text-slate-500 hover:bg-slate-100"
              >
                <X size={20} />
              </button>
            </header>

            <div className={`relative w-full bg-slate-950 ${shape === "round" ? "h-80" : "h-56"}`}>
              <Cropper
                image={sourceUrl}
                crop={crop}
                zoom={zoom}
                aspect={aspect}
                cropShape={shape}
                showGrid
                onCropChange={setCrop}
                onZoomChange={setZoom}
                onCropComplete={(_area, areaPixels) => setCropArea(areaPixels)}
              />
            </div>

            <div className="space-y-4 px-5 py-4">
              <label className="block text-sm font-medium text-slate-700">
                Zoom
                <input
                  type="range"
                  min={1}
                  max={3}
                  step={0.01}
                  value={zoom}
                  onChange={(event) => setZoom(Number(event.target.value))}
                  className="mt-2 w-full accent-blue-600"
                />
              </label>
              {error && <p role="alert" className="text-sm text-rose-600">{error}</p>}
              <div className="flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setIsOpen(false)}
                  className="rounded-lg px-4 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={saveCrop}
                  disabled={!cropArea || isSaving}
                  className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {isSaving ? "Applying..." : "Use this photo"}
                </button>
              </div>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}

export default ImageCropField;
