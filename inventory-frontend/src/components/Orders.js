import { useEffect, useState } from "react";
import { Wrapper } from "./Wrapper";
import { INVENTORY_API_BASE, PAYMENT_API_BASE } from "../config";

/**
 * Orders (checkout) page: user picks a product (by id from inventory) and quantity,
 * then submits to the payment service. Shows a simple price preview when a valid
 * product id is entered. Product list is loaded so we can show a dropdown instead
 * of raw id input for better UX.
 */
export const Orders = () => {
  const [productId, setProductId] = useState("");
  const [quantity, setQuantity] = useState("");
  const [products, setProducts] = useState([]);
  const [message, setMessage] = useState("Choose a product and quantity to see price.");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  // Load product list for the dropdown.
  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const response = await fetch(`${INVENTORY_API_BASE}/products`);
        if (!response.ok) return;
        const data = await response.json();
        if (!cancelled && Array.isArray(data)) setProducts(data);
      } catch (_) {
        // Non-blocking; user can still type an id.
      }
    }
    load();
    return () => { cancelled = true; };
  }, []);

  // When product selection changes, optionally show price hint (incl. fee).
  useEffect(() => {
    if (!productId || !quantity) {
      setMessage("Choose a product and quantity to see price.");
      return;
    }
    const q = parseInt(quantity, 10);
    if (Number.isNaN(q) || q <= 0) {
      setMessage("Enter a valid quantity.");
      return;
    }

    let cancelled = false;
    (async () => {
      try {
        const response = await fetch(`${INVENTORY_API_BASE}/products/${productId}`);
        if (!response.ok) {
          if (!cancelled) setMessage("Product not found.");
          return;
        }
        const product = await response.json();
        if (cancelled) return;
        const price = Number(product.price);
        const subtotal = price * q;
        const total = subtotal * 1.2; // fee 20%
        setMessage(`Your total (incl. fee) is $${total.toFixed(2)}`);
      } catch (_) {
        if (!cancelled) setMessage("Could not load product.");
      }
    })();
    return () => { cancelled = true; };
  }, [productId, quantity]);

  const submit = async (e) => {
    e.preventDefault();
    setError(null);
    const q = parseInt(quantity, 10);
    if (!productId.trim() || Number.isNaN(q) || q <= 0) {
      setError("Please select a product and enter a valid quantity.");
      return;
    }

    setSubmitting(true);
    try {
      const response = await fetch(`${PAYMENT_API_BASE}/orders`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: productId.trim(), quantity: q }),
      });
      if (!response.ok) {
        const text = await response.text();
        throw new Error(text || `Order failed: ${response.status}`);
      }
      setMessage("Thank you for your order!");
      setQuantity("");
      setProductId("");
    } catch (e) {
      setError(e.message || "Order failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Wrapper>
      <div className="py-5 text-center">
        <h2>Checkout</h2>
        <p className="lead">{message}</p>
      </div>

      <form onSubmit={submit}>
        {error && (
          <div className="alert alert-danger" role="alert">
            {error}
          </div>
        )}

        <div className="row g-3">
          <div className="col-sm-6">
            <label className="form-label">Product</label>
            <select
              className="form-select"
              value={productId}
              onChange={(e) => setProductId(e.target.value)}
              required
            >
              <option value="">Select a product</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} (${p.price})
                </option>
              ))}
            </select>
          </div>
          <div className="col-sm-6">
            <label className="form-label">Quantity</label>
            <input
              type="number"
              min="1"
              className="form-control"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              required
            />
          </div>
        </div>
        <hr className="my-4" />
        <button
          className="w-100 btn btn-primary btn-lg"
          type="submit"
          disabled={submitting}
        >
          {submitting ? "Placing order…" : "Buy"}
        </button>
      </form>
    </Wrapper>
  );
};
