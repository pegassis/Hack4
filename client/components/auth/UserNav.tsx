"use client";

import React from "react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import Link from "next/link";

type Props = {};

export default function UserNav({}: Props) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger className="outline-none select-none">
        <Avatar className="select-none">
          <AvatarImage src="https://4kwallpapers.com/images/wallpapers/howling-wolf-black-2048x2048-15544.png" alt="WOLF" />
          <AvatarFallback>WOLF</AvatarFallback>
        </Avatar>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuLabel>Menu</DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem>
          <Link href={"/"}>Homepage</Link>
          
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
