import { Link, useLocation } from "react-router-dom";

/**
 * Layout wrapper: top navbar + sidebar + main content.
 * Used by Products and ProductsCreate so navigation and branding are consistent.
 * Sidebar links use React Router so we get client-side navigation without full reload.
 */
export const Wrapper = (props) => {
  const location = useLocation();

  const navLinkClass = (path) =>
    `nav-link ${location.pathname === path ? "active" : ""}`;

  return (
    <>
      <header className="navbar navbar-dark sticky-top bg-dark flex-md-nowrap p-0 shadow">
        <Link
          className="navbar-brand col-md-3 col-lg-2 me-0 px-3"
          to="/"
          style={{ color: "inherit", textDecoration: "none" }}
        >
          Inventory
        </Link>
        <div className="navbar-nav">
          <div className="nav-item text-nowrap">
            <span className="nav-link px-3 text-muted">Demo</span>
          </div>
        </div>
      </header>

      <div className="container-fluid">
        <div className="row">
          <nav
            id="sidebarMenu"
            className="col-md-3 col-lg-2 d-md-block bg-light sidebar collapse"
          >
            <div className="position-sticky pt-3">
              <ul className="nav flex-column">
                <li className="nav-item">
                  <Link to="/" className={navLinkClass("/")}>
                    Products
                  </Link>
                </li>
                <li className="nav-item">
                  <Link to="/create" className={navLinkClass("/create")}>
                    Add product
                  </Link>
                </li>
                <li className="nav-item">
                  <Link to="/orders" className={navLinkClass("/orders")}>
                    Orders
                  </Link>
                </li>
              </ul>
            </div>
          </nav>

          <main className="col-md-9 ms-sm-auto col-lg-10 px-md-4">
            {props.children}
          </main>
        </div>
      </div>
    </>
  );
};
