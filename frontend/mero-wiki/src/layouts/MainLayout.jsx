import Navbar from "../components/layout/Navbar";
import Footer from "../components/layout/Footer";
import MessengerWidget from "../components/messaging/MessengerWidget";

function MainLayout({ children }) {
  return (
    <div className="flex min-h-screen flex-col bg-white">
      <Navbar />

      <main className="flex-1">
        {children}
      </main>

      <Footer />
      <MessengerWidget />
    </div>
  );
}

export default MainLayout;