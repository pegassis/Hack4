import React from "react";
import { Github, Linkedin, Twitter, Facebook } from "lucide-react";
import { allPages, allResources, allContacts } from "@/datas/footerItems";
import Link from "next/link";
import MaxWidthContainer from "./MaxWidthContainer";

type Props = {};

export default function Footer({}: Props) {
  return (
    <footer className="bg-gray-900 p-5 text-gray-100">
      <MaxWidthContainer>
        <div className="">

          <div className=" border-gray-800 text-center">
            <p className="text-gray-400 text-lg">
               WOLF {new Date().getFullYear()}.
              
            </p>
          </div>
        </div>
      </MaxWidthContainer>
    </footer>
  );
}
