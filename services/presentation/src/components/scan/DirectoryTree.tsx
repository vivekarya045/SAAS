import React, { useState } from "react";

interface FFUFResultSectionProps {
  ffufResults: any[]; // Can be strings or objects
  baseUrl: string; // e.g., "https://sub.example.com"
}

// Parse the FFUF result - handle both string format and object format
const parseFFUF = (results: any[]) => {
  if (!Array.isArray(results)) return [];
  
  return results.map((item) => {
    // Handle object format (new JSON output from ffuf)
    if (typeof item === 'object' && item !== null) {
      const url = item.url || item.path || '';
      const status = item.status || item.status_code || '';
      const pathMatch = url.match(/\/([^?#]+)/);
      const path = pathMatch ? pathMatch[0] : url;
      const parts = path.split("/").filter(Boolean);
      return { fullPath: path, parts, status: String(status) };
    }
    
    // Handle string format (old format)
    if (typeof item === 'string') {
      const [pathPart, statusPart] = item.split(" [Status: ");
      const status = statusPart?.replace("]", "") || "";
      const parts = pathPart.split("/").filter(Boolean);
      return { fullPath: pathPart, parts, status };
    }
    
    // Fallback for unexpected formats
    return { fullPath: String(item), parts: [], status: '' };
  });
};

const FFUFResultSection: React.FC<FFUFResultSectionProps> = ({
  ffufResults,
  baseUrl,
}) => {
  const cleanedBaseUrl = baseUrl.replace(/\/$/, ""); // ensure no trailing slash
  const [showAll, setShowAll] = useState(false);
  
  const INITIAL_DISPLAY_COUNT = 10;
  const hasMore = Array.isArray(ffufResults) && ffufResults.length > INITIAL_DISPLAY_COUNT;
  const displayResults = showAll ? ffufResults : (ffufResults || []).slice(0, INITIAL_DISPLAY_COUNT);

  return (
    <div className="modal-section">
      <br />
      <h3 className="modal-section-title text-green-500 text-xl font-bold">
        &gt;&gt; Directory Bruteforce Results (FFUF)
      </h3>

      <div className="modal-section-content">
        <div className="modal-grid-item md:col-span-2">
          <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">
            FFUF Matches
          </div>
          <div className="modal-grid-value text-primary flex flex-col gap-1 mt-2">
            {Array.isArray(ffufResults) && ffufResults.length > 0 ? (
              <>
                {parseFFUF(displayResults).map(({ fullPath, parts, status }, idx) => {
                const isFolder = fullPath.endsWith("/");
                const depth = parts.length - 1;

                const colorClass =
                  status === "200"
                    ? "text-green-400"
                    : status === "301"
                    ? "text-yellow-400"
                    : "text-gray-400";

                const cleanPath = fullPath.replace(/\/$/, ""); // remove trailing slash
                const fullURL = `${cleanedBaseUrl}/${cleanPath}`;

                return (
                  <div
                    key={idx}
                    style={{ paddingLeft: `${depth * 1.25}rem` }}
                    className={`py-1 flex items-center text-sm font-mono ${colorClass}`}
                  >
                    <span className="mr-2">{"📁" }</span>
                    <a
                      href={fullURL}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="hover:underline"
                    >
                      {fullPath}{" "}
                      <span className="text-xs opacity-60 ml-1">
                        ({status})
                      </span>
                    </a>
                  </div>
                );
              })}
              {hasMore && (
                <button
                  onClick={() => setShowAll(!showAll)}
                  className="mt-3 px-4 py-2 bg-blue-500/20 hover:bg-blue-500/30 border border-blue-500/40 rounded-lg text-blue-300 text-sm font-medium transition-colors"
                >
                  {showAll 
                    ? `▲ Show Less (hiding ${ffufResults.length - INITIAL_DISPLAY_COUNT} results)` 
                    : `▼ Show All (${ffufResults.length - INITIAL_DISPLAY_COUNT} more results)`
                  }
                </button>
              )}
              </>
            ) : (
              <div className="flex flex-col gap-2">
                <span className="text-green-400 text-sm font-semibold">✅ Directory scan completed - No hidden directories found</span>
                <span className="text-gray-400 text-xs">
                  FFUF automatically scanned during the main scan and found no accessible directories. This is normal for secure subdomains with restricted directory indexing.
                </span>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default FFUFResultSection;
