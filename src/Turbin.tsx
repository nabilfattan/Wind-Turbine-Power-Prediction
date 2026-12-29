import { Maximize, Minimize } from 'lucide-react'

export function Turbin({ speed = 0 }: { speed?: number }) {
  return (
    <div className="scene">
      <svg
        viewBox="0 0 560 420"
        role="img"
        aria-label="Ilustrasi turbin angin"
      >
        <defs>
          <linearGradient id="steel">
            <stop stopColor="#839db9" />
            <stop offset=".2" stopColor="#e4edf6" />
            <stop offset=".43" stopColor="#fff" />
            <stop offset=".7" stopColor="#c9d7e6" />
            <stop offset="1" stopColor="#8097b2" />
          </linearGradient>
          <linearGradient id="shell" x2="0" y2="1">
            <stop stopColor="#fff" />
            <stop offset=".53" stopColor="#dce8f2" />
            <stop offset="1" stopColor="#7289a3" />
          </linearGradient>
          <radialGradient id="hub" cx=".28" cy=".27" r=".76">
            <stop stopColor="white" />
            <stop offset=".56" stopColor="#e3ebf5" />
            <stop offset="1" stopColor="#839bb4" />
          </radialGradient>
          <linearGradient id="air" gradientUnits="userSpaceOnUse" x2="560">
            <stop stopColor="#38aaff" stopOpacity="0" />
            <stop offset=".18" stopColor="#61baff" />
            <stop offset=".58" stopColor="#a9deff" />
            <stop offset=".72" stopColor="#58baff" />
            <stop offset="1" stopColor="#42b5fa" stopOpacity="0" />
          </linearGradient>
          <radialGradient id="shadow">
            <stop stopColor="#5c7da4" stopOpacity=".5" />
            <stop offset="1" stopColor="#7397bb" stopOpacity="0" />
          </radialGradient>
          <g id="blade">
            <path
              d="M-6 -8 C-6 -31 -16 -34 -13 -53 L-1 -161 Q0 -170 3 -167 L8 -55 Q10 -34 6 -8Z"
              fill="url(#steel)"
              stroke="#96abc4"
              strokeWidth=".6"
            />
            <path
              d="M-2 -150 L-1 -161 Q0 -170 3 -167 L4 -150Z M-3 -143L-2.5 -147H4L4.4 -143Z"
              fill="#e04b40"
            />
          </g>
        </defs>
        <g
          opacity={speed ? 0.45 : 0}
          stroke="url(#air)"
          strokeWidth="2"
          fill="none"
        >
          {[0, 1, 2, 3].map((i) => (
            <path
              key={i}
              transform={`translate(0 ${i * 23})`}
              d="M0 147 C133 166 140 130 255 123 S373 55 560 80"
            />
          ))}
        </g>
        <g
          transform="translate(268 378) scale(1 .18)"
          fill="none"
          stroke="#b7d6ed"
          strokeWidth="2"
        >
          <circle r="95" />
          <circle r="150" />
          <circle r="201" strokeDasharray="1 20" strokeWidth="12" />
          <circle r="195" />
          <path d="M-207 0H207 M0 -207V207 M-142 -142L142 142 M-142 142L142 -142" />
          <ellipse rx="132" ry="145" fill="url(#shadow)" stroke="none" />
        </g>
        <path
          d="M257 167 L248 383 Q268 390 288 383 L279 167Z"
          fill="url(#steel)"
          stroke="#a0b5ca"
        />
        <path d="M256 173H280V186Q268 190 256 186Z" fill="url(#shell)" />
        <path
          d="M289 134v-23m-6 5h12m-18 11v-12m25 16v-7"
          stroke="#8ba3bb"
          strokeWidth="1.5"
        />
        <path
          d="M244 143 Q247 125 270 126 L311 129 Q320 130 320 140 L320 155 Q320 160 310 162 L268 178H244Z"
          fill="url(#shell)"
          stroke="#9cb1c6"
        />
        <path d="M268 127Q276 129 276 140V174M276 136H319M302 136V164" stroke="#a6b8c9" fill="none" />
        <g transform="translate(252 157) scale(1.12 .92)">
          <g transform="rotate(-23)">
            <g
              className={speed ? 'rotor' : ''}
              style={{ animationDuration: `${Math.max(4, 14 - speed * 0.6)}s` }}
            >
              <use href="#blade" />
              <use href="#blade" transform="rotate(120)" />
              <use href="#blade" transform="rotate(240)" />
            </g>
          </g>
          <ellipse rx="16" ry="19" fill="url(#hub)" stroke="#9aacc0" />
        </g>
      </svg>
      {document.fullscreenEnabled && (
        <button
          type="button"
          aria-label="Alihkan layar penuh ilustrasi turbin"
          onClick={(event) => {
            if (document.fullscreenElement) void document.exitFullscreen()
            else void event.currentTarget.parentElement?.requestFullscreen()
          }}
        >
          <Maximize size={22} />
          <Minimize size={22} />
        </button>
      )}
    </div>
  )
}
