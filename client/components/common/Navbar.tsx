import Link from "next/link";
import MaxWidthContainer from "../layouts/MaxWidthContainer";

type Props = {};

export default async function Navbar({}: Props) {
  return (
    <main className="bg-gray-900 py-4 border-b-2 border-gray-800">
      <MaxWidthContainer>
        <nav className="flex flex-row items-center justify-between">
          <Link href="/">
            <h2 className="text-xl font-black text-white">WOLF</h2>
          </Link>

          <div className="flex items-center justify-center space-x-2">
            {/* Navigation empty - app is now single-page */}
          </div>
        </nav>
      </MaxWidthContainer>
    </main>
  );
}
