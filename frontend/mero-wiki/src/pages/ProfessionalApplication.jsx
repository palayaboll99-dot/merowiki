import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import apiClient from "../api/client";
import ImageCropField from "../components/professionals/ImageCropField";

const initialForm = {
  category: "",
  name: "",
  phone: "",
  description: "",
  location: "",
  is_available: true,
};

const fields = [
  ["work_photo_1", "Work photo 1"],
  ["work_photo_2", "Work photo 2"],
  ["work_photo_3", "Work photo 3"],
  ["work_photo_4", "Work photo 4"],
  ["work_photo_5", "Work photo 5"],
];

function RequiredMark() {
  return <span aria-label="required" className="ml-3 text-xs font-bold text-rose-600">*</span>;
}

function getErrorMessage(error) {
  const errors = error.response?.data?.errors;
  if (errors) {
    const firstError = Object.values(errors).flat(Infinity)[0];
    if (firstError) {
      return typeof firstError === "object" ? firstError.message : firstError;
    }
  }
  return "Unable to save your professional profile. Please try again.";
}

function ProfessionalApplication() {
  const navigate = useNavigate();
  const [categories, setCategories] = useState([]);
  const [professional, setProfessional] = useState(null);
  const [userEmail, setUserEmail] = useState("");
  const [form, setForm] = useState(initialForm);
  const [croppedImages, setCroppedImages] = useState({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const loadForm = async () => {
      try {
        const response = await apiClient.get("/professional-application/");
        setCategories(response.data.categories);
        setUserEmail(response.data.email);
        if (response.data.professional) {
          setProfessional(response.data.professional);
          setForm({
            category: response.data.professional.category,
            name: response.data.professional.name,
            phone: response.data.professional.phone,
            description: response.data.professional.description,
            location: response.data.professional.location,
            is_available: response.data.professional.is_available,
          });
        } else {
          setForm((current) => ({ ...current, name: response.data.full_name }));
        }
      } catch {
        setError("Unable to load the professional application form.");
      } finally {
        setLoading(false);
      }
    };

    loadForm();
  }, []);

  const updateField = (event) => {
    const { name, value, checked, type } = event.target;
    setForm((current) => ({
      ...current,
      [name]: type === "checkbox" ? checked : value,
    }));
  };

  const handleCroppedImage = (name, file) => {
    setCroppedImages((current) => ({ ...current, [name]: file }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");

    if (!professional?.profile && !croppedImages.profile) {
      setError("Choose and crop a profile photo before saving.");
      return;
    }
    if (!professional?.cover_photo && !croppedImages.cover_photo) {
      setError("Choose and crop a cover photo before saving.");
      return;
    }

    setSubmitting(true);

    try {
      const data = new FormData(event.currentTarget);
      if (croppedImages.profile) data.set("profile", croppedImages.profile);
      if (croppedImages.cover_photo) data.set("cover_photo", croppedImages.cover_photo);
      await apiClient.post(
        "/professional-application/",
        data,
        { headers: { "Content-Type": "multipart/form-data" } },
      );
      navigate("/professionals");
    } catch (submitError) {
      setError(getErrorMessage(submitError));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <main className="mx-auto max-w-3xl px-6 py-16 text-center">Loading application form...</main>;
  }

  return (
    <main className="min-h-screen bg-gray-50 px-4 py-12 sm:px-6">
      <section className="mx-auto max-w-3xl rounded-2xl bg-white p-6 shadow-sm sm:p-10">
        <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">Professional profile</p>
        <h1 className="mt-2 text-3xl font-bold text-gray-900">
          {professional ? "Update your professional profile" : "Become a professional"}
        </h1>
        <p className="mt-3 text-gray-600">
          Add your service details and photos so customers can find and contact you.
          Your account email will be used for your listing.
        </p>
        <p className="mt-3 text-right text-xs text-gray-500">
          <span className="font-bold text-rose-600">*</span> Required
        </p>

        {error && (
          <div role="alert" className="mt-6 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <form className="mt-8 space-y-6" onSubmit={handleSubmit}>
          <div className="grid gap-6 sm:grid-cols-2">
            <label className="block text-sm font-medium text-gray-700">
              <span className="flex items-center justify-between">
                Profession <RequiredMark />
              </span>
              <select
                name="category"
                required
                value={form.category}
                onChange={updateField}
                className="mt-2 w-full rounded-lg border border-gray-300 bg-white px-3 py-2.5"
              >
                <option value="">Choose your profession</option>
                {categories.map((category) => (
                  <option key={category.value} value={category.value}>{category.label}</option>
                ))}
              </select>
            </label>

            <label className="block text-sm font-medium text-gray-700">
              <span className="flex items-center justify-between">
                Display name <RequiredMark />
              </span>
              <input
                name="name"
                required
                maxLength={100}
                value={form.name}
                onChange={updateField}
                className="mt-2 w-full rounded-lg border border-gray-300 px-3 py-2.5"
              />
            </label>

            <label className="block text-sm font-medium text-gray-700">
              <span className="flex items-center justify-between">
                Account email <RequiredMark />
              </span>
              <input
                type="email"
                value={userEmail}
                readOnly
                className="mt-2 w-full rounded-lg border border-gray-300 bg-gray-50 px-3 py-2.5 text-gray-600"
              />
            </label>

            <label className="block text-sm font-medium text-gray-700">
              <span className="flex items-center justify-between">
                Phone number <RequiredMark />
              </span>
              <input
                name="phone"
                required
                type="tel"
                value={form.phone}
                onChange={updateField}
                placeholder="+977 98XXXXXXXX"
                className="mt-2 w-full rounded-lg border border-gray-300 px-3 py-2.5"
              />
            </label>

            <label className="block text-sm font-medium text-gray-700">
              <span className="flex items-center justify-between">
                Service location <RequiredMark />
              </span>
              <input
                name="location"
                required
                maxLength={100}
                value={form.location}
                onChange={updateField}
                placeholder="City or neighborhood"
                className="mt-2 w-full rounded-lg border border-gray-300 px-3 py-2.5"
              />
            </label>
          </div>

          <label className="block text-sm font-medium text-gray-700">
            <span className="flex items-center justify-between">
              About your service <RequiredMark />
            </span>
            <textarea
              name="description"
              required
              value={form.description}
              onChange={updateField}
              rows={5}
              className="mt-2 w-full rounded-lg border border-gray-300 px-3 py-2.5"
              placeholder="Describe your experience and the services you offer"
            />
          </label>

          <div>
            <div className="text-sm font-medium text-gray-700">
              <span className="flex items-center justify-between">
                Profile photo {!professional?.profile && <RequiredMark />}
              </span>
              <ImageCropField
                name="profile"
                label="Profile photo"
                aspect={1}
                shape="round"
                currentImage={professional?.profile || ""}
                required={!professional?.profile}
                onCropped={handleCroppedImage}
              />
            </div>
          </div>

          <div>
            <div className="text-sm font-medium text-gray-700">
              <span className="flex items-center justify-between">
                Cover photo {!professional?.cover_photo && <RequiredMark />}
              </span>
              <ImageCropField
                name="cover_photo"
                label="Cover photo"
                aspect={3}
                shape="rect"
                currentImage={professional?.cover_photo || ""}
                required={!professional?.cover_photo}
                onCropped={handleCroppedImage}
              />
            </div>
          </div>

          <div className="grid gap-5 sm:grid-cols-2">
            {fields.map(([name, label]) => (
              <label key={name} className="block text-sm font-medium text-gray-700">
                {label} <span className="font-normal text-gray-500">(optional)</span>
                <input
                  name={name}
                  type="file"
                  accept="image/*"
                  className="mt-2 block w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm"
                />
                {professional?.[name] && (
                  <a className="mt-2 inline-block text-sm text-blue-600 underline" href={professional[name]} target="_blank" rel="noreferrer">
                    View current photo
                  </a>
                )}
              </label>
            ))}
          </div>

          <label className="flex items-center gap-3 text-sm font-medium text-gray-700">
            <input
              name="is_available"
              type="checkbox"
              checked={form.is_available}
              onChange={updateField}
              className="h-4 w-4 rounded border-gray-300 text-blue-600"
            />
            I am currently available for bookings
          </label>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-blue-600 px-5 py-3 font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60 sm:w-auto"
          >
            {submitting ? "Saving..." : professional ? "Save changes" : "Create professional profile"}
          </button>
        </form>
      </section>
    </main>
  );
}

export default ProfessionalApplication;
