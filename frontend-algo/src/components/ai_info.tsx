"use client";

interface AIInfoModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export default function AIInfoModal({ isOpen, onClose }: AIInfoModalProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
      <div className="bg-white dark:bg-zinc-800 rounded-xl shadow-2xl max-w-3xl w-full max-h-[85vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="px-6 py-4 border-b border-zinc-200 dark:border-zinc-700 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg">
              <svg
                className="w-6 h-6 text-white"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
            </div>
            <div>
              <h2 className="text-xl font-bold text-zinc-900 dark:text-zinc-50">
                AI Alternates Information
              </h2>
              <p className="text-sm text-zinc-500 dark:text-zinc-400">
                Supported and unsupported component types
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-zinc-100 dark:hover:bg-zinc-700 rounded-lg transition-colors"
          >
            <svg
              className="w-5 h-5 text-zinc-500 dark:text-zinc-400"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6">
          {/* Supported Components */}
          <div className="mb-6">
            <div className="flex items-center gap-2 mb-4">
              <div className="w-8 h-8 rounded-full bg-green-100 dark:bg-green-900/30 flex items-center justify-center">
                <svg
                  className="w-5 h-5 text-green-600 dark:text-green-400"
                  fill="currentColor"
                  viewBox="0 0 20 20"
                >
                  <path
                    fillRule="evenodd"
                    d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                    clipRule="evenodd"
                  />
                </svg>
              </div>
              <h3 className="text-lg font-semibold text-green-900 dark:text-green-100">
                ✓ Supported Components
              </h3>
            </div>

            <div className="grid gap-3">
              {/* Chip Resistors */}
              <div className="p-4 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg">
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 bg-green-100 dark:bg-green-900/50 rounded-lg flex items-center justify-center flex-shrink-0">
                    <span className="text-lg">⚡</span>
                  </div>
                  <div className="flex-1">
                    <h4 className="font-semibold text-zinc-900 dark:text-zinc-50 mb-1">
                      Chip Resistors
                    </h4>
                    <p className="text-sm text-zinc-600 dark:text-zinc-400 mb-2">
                      Simple passive components with standardized values and
                      packages
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {[
                        "Yageo",
                        "Vishay",
                        "Panasonic",
                        "KOA",
                        "Stackpole",
                        "Rohm",
                      ].map((vendor) => (
                        <span
                          key={vendor}
                          className="px-2 py-0.5 bg-white dark:bg-zinc-800 border border-green-200 dark:border-green-700 rounded text-xs font-medium text-green-700 dark:text-green-300"
                        >
                          {vendor}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* MLCCs */}
              <div className="p-4 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg">
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 bg-green-100 dark:bg-green-900/50 rounded-lg flex items-center justify-center flex-shrink-0">
                    <span className="text-lg">🔋</span>
                  </div>
                  <div className="flex-1">
                    <h4 className="font-semibold text-zinc-900 dark:text-zinc-50 mb-1">
                      MLCCs (Ceramic Capacitors)
                    </h4>
                    <p className="text-sm text-zinc-600 dark:text-zinc-400 mb-2">
                      Validated with strict dielectric matching (X7R ≠ X5R)
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {[
                        "Murata",
                        "TDK",
                        "Samsung",
                        "Yageo",
                        "Kemet",
                        "AVX",
                      ].map((vendor) => (
                        <span
                          key={vendor}
                          className="px-2 py-0.5 bg-white dark:bg-zinc-800 border border-green-200 dark:border-green-700 rounded text-xs font-medium text-green-700 dark:text-green-300"
                        >
                          {vendor}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* Ferrite Beads */}
              <div className="p-4 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg">
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 bg-green-100 dark:bg-green-900/50 rounded-lg flex items-center justify-center flex-shrink-0">
                    <span className="text-lg">🧲</span>
                  </div>
                  <div className="flex-1">
                    <h4 className="font-semibold text-zinc-900 dark:text-zinc-50 mb-1">
                      Ferrite Beads
                    </h4>
                    <p className="text-sm text-zinc-600 dark:text-zinc-400 mb-2">
                      Current rating strictly validated (must be ≥ original)
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {["Murata", "TDK", "Würth Elektronik"].map((vendor) => (
                        <span
                          key={vendor}
                          className="px-2 py-0.5 bg-white dark:bg-zinc-800 border border-green-200 dark:border-green-700 rounded text-xs font-medium text-green-700 dark:text-green-300"
                        >
                          {vendor}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* TVS Diodes & Inductors */}
              <div className="grid sm:grid-cols-2 gap-3">
                <div className="p-4 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg">
                  <div className="w-10 h-10 bg-green-100 dark:bg-green-900/50 rounded-lg flex items-center justify-center mb-2">
                    <span className="text-lg">🛡️</span>
                  </div>
                  <h4 className="font-semibold text-zinc-900 dark:text-zinc-50 mb-1">
                    TVS Diodes
                  </h4>
                  <p className="text-xs text-zinc-600 dark:text-zinc-400">
                    Polarity-matched protection diodes
                  </p>
                </div>
                <div className="p-4 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg">
                  <div className="w-10 h-10 bg-green-100 dark:bg-green-900/50 rounded-lg flex items-center justify-center mb-2">
                    <span className="text-lg">🌀</span>
                  </div>
                  <h4 className="font-semibold text-zinc-900 dark:text-zinc-50 mb-1">
                    Inductors
                  </h4>
                  <p className="text-xs text-zinc-600 dark:text-zinc-400">
                    Conservative matching for safety
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Unsupported/Restricted Components */}
          <div>
            <div className="flex items-center gap-2 mb-4">
              <div className="w-8 h-8 rounded-full bg-red-100 dark:bg-red-900/30 flex items-center justify-center">
                <svg
                  className="w-5 h-5 text-red-600 dark:text-red-400"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
              </div>
              <h3 className="text-lg font-semibold text-red-900 dark:text-red-100">
                ✗ Not Supported (Manual Review Required)
              </h3>
            </div>

            <div className="grid gap-3">
              {/* Complex ICs */}
              <div className="p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 bg-red-100 dark:bg-red-900/50 rounded-lg flex items-center justify-center flex-shrink-0">
                    <span className="text-lg">🚫</span>
                  </div>
                  <div className="flex-1">
                    <h4 className="font-semibold text-zinc-900 dark:text-zinc-50 mb-1">
                      Complex ICs (Microcontrollers, FPGAs, Processors)
                    </h4>
                    <p className="text-sm text-zinc-600 dark:text-zinc-400">
                      <strong>Why:</strong> Pin-compatibility, firmware
                      differences, and subtle electrical variations make AI
                      suggestions unsafe. Requires expert verification.
                    </p>
                  </div>
                </div>
              </div>

              {/* Connectors */}
              <div className="p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 bg-red-100 dark:bg-red-900/50 rounded-lg flex items-center justify-center flex-shrink-0">
                    <span className="text-lg">🔌</span>
                  </div>
                  <div className="flex-1">
                    <h4 className="font-semibold text-zinc-900 dark:text-zinc-50 mb-1">
                      Connectors
                    </h4>
                    <p className="text-sm text-zinc-600 dark:text-zinc-400">
                      <strong>Why:</strong> Mechanical fit, mating
                      compatibility, and PCB footprint variations require
                      physical verification.
                    </p>
                  </div>
                </div>
              </div>

              {/* Other Complex Parts */}
              <div className="p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 bg-red-100 dark:bg-red-900/50 rounded-lg flex items-center justify-center flex-shrink-0">
                    <span className="text-lg">⚠️</span>
                  </div>
                  <div className="flex-1">
                    <h4 className="font-semibold text-zinc-900 dark:text-zinc-50 mb-1">
                      Unknown/Unclassified Components
                    </h4>
                    <p className="text-sm text-zinc-600 dark:text-zinc-400">
                      <strong>Why:</strong> Cannot reliably determine
                      specifications and equivalencies without proper
                      classification.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-zinc-200 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-900">
          <div className="flex items-start gap-2">
            <svg
              className="w-5 h-5 text-blue-600 dark:text-blue-400 flex-shrink-0 mt-0.5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
              />
            </svg>
            <p className="text-xs text-zinc-600 dark:text-zinc-400">
              <strong>Safety First:</strong> All AI-generated alternates undergo
              multi-layer validation including vendor approval, specification
              matching, and EMS safety checks. Processing time: 2-4 seconds per
              component.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
