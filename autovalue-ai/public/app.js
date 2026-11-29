const form = document.querySelector("#estimate-form");
const button = document.querySelector("#submit-button");
const errorBox = document.querySelector("#form-error");
const emptyResult = document.querySelector("#result-empty");
const resultValue = document.querySelector("#result-value");
const money = new Intl.NumberFormat("en-PK", { maximumFractionDigits: 0 });
const apiBase = window.location.pathname.startsWith("/autovalue-ai") || window.location.pathname.startsWith("/api/autovalue")
  ? "/api/autovalue"
  : "";

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorBox.hidden = true;
  button.disabled = true;
  button.innerHTML = 'Estimating… <span aria-hidden="true">↗</span>';

  const values = Object.fromEntries(new FormData(form).entries());
  const payload = {
    ...values,
    year: Number(values.year),
    mileage_km: Number(values.mileage_km),
    engine_value: Number(values.engine_value),
    feature_count: Number(values.feature_count || 0),
  };

  try {
    const response = await fetch(`${apiBase}/predict`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) {
      const detail = Array.isArray(result.detail)
        ? result.detail.map((item) => item.msg).join(" ")
        : result.detail;
      throw new Error(detail || "We couldn't create an estimate. Please review the details and try again.");
    }

    document.querySelector("#price-main").textContent = `PKR ${money.format(result.estimated_price_pkr)}`;
    document.querySelector("#price-low").textContent = `PKR ${money.format(result.estimated_range_low_pkr)}`;
    document.querySelector("#price-high").textContent = `PKR ${money.format(result.estimated_range_high_pkr)}`;
    document.querySelector("#price-note").textContent = result.note;
    emptyResult.hidden = true;
    resultValue.hidden = false;
    document.querySelector("#result-card").scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (error) {
    errorBox.textContent = error.message || "Something went wrong. Please try again.";
    errorBox.hidden = false;
  } finally {
    button.disabled = false;
    button.innerHTML = 'Estimate my car <span aria-hidden="true">↗</span>';
  }
});
