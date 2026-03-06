"use server";

export async function sendAccidentAlert({
  latitude,
  longitude,
}: {
  latitude: string;
  longitude: string;
}) {
  const currentTime = new Date().toLocaleString();
  const googleMapLink = `https://www.google.com/maps/search/?api=1&query=${latitude},${longitude}`;
  
  const payload = {
    _subject: "🚨 Accident Alert - Immediate Attention Required",
    time: currentTime,
    latitude: latitude,
    longitude: longitude,
    google_maps_link: googleMapLink,
    message: `Accident Detected!\nTime: ${currentTime}\nLocation: Lat ${latitude}, Long ${longitude}\nGoogle Maps: ${googleMapLink}`,
  };

  try {
    const response = await fetch(`https://formsubmit.co/ajax/vanghostar.plays@gmail.com`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Accept": "application/json",
      },
      body: JSON.stringify(payload),
    });

    if (response.ok) {
      return { success: true };
    } else {
      throw new Error("Failed to send email");
    }
  } catch (error) {
    console.error("Error sending email:", error);
    throw error;
  }
}

