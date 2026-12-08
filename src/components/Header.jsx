import { Scale } from "lucide-react";

function Header() {
  return (
    <header className="header">
      <div className="logo">
        <Scale size={28} />
        <h2>LegalBot</h2>
      </div>

      <span>Assistant juridique marocain</span>
    </header>
  );
}

export default Header;
