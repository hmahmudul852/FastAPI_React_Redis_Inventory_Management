import { Wrapper } from "./Wrapper";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { INVENTORY_API_BASE } from "../config";

/**
 * Create-product form: name, price, quantity.
 * Submits to the inventory API and redirects to the product list on success.
 * Inputs are controlled and we send numeric price/quantity for the backend.
 */
export const ProductsCreate = () => {
  const [name, setName] = useState("");
  const [price, setPrice] = useState("");
  const [quantity, setQuantity] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const navigate = useNavigate();

  const submit = async (e) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);

    const numPrice = parseFloat(price);
    const numQty = parseInt(quantity, 10);
    if (Number.isNaN(numPrice) || numPrice < 0 || Number.isNaN(numQty) || numQty < 0) {
      setError("Price and quantity must be valid non-negative numbers.");
      setSubmitting(false);
      return;
    }

    try {
      const response = await fetch(`${INVENTORY_API_BASE}/products`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: name.trim(),
          price: numPrice,
          quantity: numQty,
        }),
      });
      if (!response.ok) {
        const text = await response.text();
        throw new Error(text || `HTTP ${response.status}`);
      }
      navigate("/");
    } catch (e) {
      setError(e.message || "Failed to create product");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Wrapper>
      <form className="mt-3" onSubmit={submit}>
        {error && (
          <div className="alert alert-danger" role="alert">
            {error}
          </div>
        )}

        <div className="form-floating pb-3">
          <input
            className="form-control"
            placeholder="Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
          <label>Name</label>
        </div>

        <div className="form-floating pb-3">
          <input
            type="number"
            step="any"
            min="0"
            className="form-control"
            placeholder="Price"
            value={price}
            onChange={(e) => setPrice(e.target.value)}
            required
          />
          <label>Price</label>
        </div>

        <div className="form-floating pb-3">
          <input
            type="number"
            min="0"
            className="form-control"
            placeholder="Quantity"
            value={quantity}
            onChange={(e) => setQuantity(e.target.value)}
            required
          />
          <label>Quantity</label>
        </div>

        <button
          className="w-100 btn btn-lg btn-primary"
          type="submit"
          disabled={submitting}
        >
          {submitting ? "Submitting…" : "Submit"}
        </button>
      </form>
    </Wrapper>
  );
};
