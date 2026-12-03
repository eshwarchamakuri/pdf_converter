import { Link } from 'react-router-dom';

export default function Footer() {
  return (
    <footer className="footer">
      <div className="container footer-inner">
        <div>
          <strong>PDF Converter – All-in-One PDF Tools</strong> &middot; B.Tech Mini Project
        </div>
        <div className="footer-links">
          <Link to="/">Home</Link>
          <Link to="/tools">All Tools</Link>
          <Link to="/about">About</Link>
          <Link to="/contact">Contact</Link>
        </div>
      </div>
    </footer>
  );
}
