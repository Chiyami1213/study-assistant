"""The icons of the courses: a course keeps `svg:<name>` (a drawing below, in one color so it can take the color of the text) or `:material/<name>:` (a few simple drawings of the Material icons the app offered).
`svg_text(icon)` is the drawing as SVG text (stroke black, tinted when drawn), or None when the icon is not known."""

_SVG = {
    # Uniform flow around a cylinder
    "flow_cylinder": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.6' stroke-linecap='round'><circle cx='12' cy='12' r='4'/>"
        "<path d='M2 8C7 8 8 3.5 12 3.5S17 8 22 8M2 16C7 16 8 20.5 12 20.5S17 16 22 16M2 12H6.5M17.5 12H22'/></svg>"
    ),
    # Concentric glowing rings around a bright core (ion thruster plume)
    "ion_rings": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.6'><circle cx='12' cy='12' r='1.3' fill='black' stroke='none'/>"
        "<circle cx='12' cy='12' r='3.9'/><circle cx='12' cy='12' r='7'/><circle cx='12' cy='12' r='10'/></svg>"
    ),
    # Electron: sphere with spin axis arrow and rotation ring
    "spin_electron": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'><circle cx='12' cy='12' r='5.2'/>"
        "<ellipse cx='12' cy='13' rx='9.6' ry='2.8'/><path d='M12 1V6.8M9.8 3.4L12 1L14.2 3.4M12 18V23'/>"
        "<path d='M18.6 9.2L21 11.2L17.8 11.7'/></svg>"
    ),
    # Simplified anatomy figure: head, torso with open chest cavity showing lungs
    # Vitruvian Man: circle, square and a figure with two arm and two leg poses
    "anatomy_body": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.2' stroke-linecap='round' stroke-linejoin='round'>"
        "<circle cx='12' cy='12' r='10.6'/>"
        "<circle cx='12' cy='6.6' r='1.1' fill='black'/>"
        "<path d='M12 7.8V13.2M5 9.8H19M6.4 6L12 8.6L17.6 6M12 13.2L8.2 19.6M12 13.2L15.8 19.6'/></svg>"
    ),
    # Ringed planet with an orbiting body
    "orbit_planet": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.7' stroke-linecap='round'><circle cx='12' cy='11.5' r='7'/>"
        "<ellipse cx='12' cy='13' rx='10.5' ry='3' transform='rotate(-20 12 13)'/>"
        "<circle cx='15.5' cy='14.8' r='2.1' fill='black' stroke='none'/></svg>"
    ),
    # Globe with rising bar chart and trend arrow
    "macro_globe": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.4' stroke-linecap='round' stroke-linejoin='round'>"
        "<circle cx='8.2' cy='11.8' r='6.8'/><ellipse cx='8.2' cy='11.8' rx='3' ry='6.8'/>"
        "<path d='M1.4 11.8H15M8.2 5V18.6'/>"
        "<path d='M21.2 15C21.2 13.6 16.2 13.4 16.2 15.6C16.2 17.8 21.2 17.2 21.2 19.4C21.2 21.4 16.2 21.2 16.2 19.8M18.7 12.6V22'/>"
        "<path d='M11.5 11.2L15.6 8L17.2 9.6L21.6 5.6M19 5.4H22V8.4'/></svg>"
    ),
    # Beam steam engine: flywheel, pillar and rocking beam, cylinder, base
    "steam_engine": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.4' stroke-linecap='round' stroke-linejoin='round'>"
        "<circle cx='7' cy='14.2' r='5.6'/><circle cx='7' cy='14.2' r='1' fill='black'/>"
        "<path d='M7 8.6V19.8M2.2 11.4L11.8 17M2.2 17L11.8 11.4'/>"
        "<path d='M2 21.8H22M13.2 21.8V6.5M4.6 3.8L19.4 5.2M4.6 3.8V8.6'/>"
        "<rect x='16.4' y='11' width='4' height='8.4'/><path d='M18.4 5.4V11'/></svg>"
    ),
    # Supply and demand curves crossing on price/quantity axes
    "supply_demand": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'>"
        "<path d='M3.5 2.5V20.5H21.5'/><path d='M7 5.5L19 17M7 17L19 6.5'/></svg>"
    ),
    # Venturi tube: pipe narrowing in the middle, pressure tap and flow arrow
    "venturi": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'>"
        "<path d='M2 6.5H7C9.2 6.5 9.6 9.3 12 9.3S14.8 6.5 17 6.5H22M2 17.5H7C9.2 17.5 9.6 14.7 12 14.7S14.8 17.5 17 17.5H22'/>"
        "<path d='M12 9.3V2.5M4.5 12H19.5M16.8 10L19.5 12L16.8 14'/></svg>"
    ),
    # Airfoil with lift arrow and streamline over the top
    "airfoil_lift": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.4' stroke-linecap='round' stroke-linejoin='round'>"
        "<path d='M2.5 17.2C2.5 14.8 5.5 14 9.5 14.4C14 14.9 18.2 17 21.5 19.4C16 19.4 8 20.2 3.6 18.8C2.9 18.5 2.5 18 2.5 17.2Z' "
        "fill='black'/><path d='M9.4 13V3M7.2 5.2L9.4 3L11.6 5.2'/>"
        "<path d='M1.5 11.2C5 10 9.5 9.8 14 11C18 12 20 13.4 22.5 14.2'/></svg>"
    ),
    # Three wavy rising arrows (heat transfer)
    "heat_arrows": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'><path d='M5 21C2.5 18 7.5 15 5 12S2.5 7 5 4M2.8 6.4L5 3.6L7.2 6.4M12 21C9.5 18 14.5 15 12 12S9.5 7 12 4M9.8 6.4L12 3.6L14.2 6.4M19 21C16.5 18 21.5 15 19 12S16.5 7 19 4M16.8 6.4L19 3.6L21.2 6.4'/></svg>"
    ),
    # Atom: three tilted orbits, nucleus and electrons
    "atom": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.2'><ellipse cx='12' cy='12' rx='3.4' ry='10.4'/>"
        "<ellipse cx='12' cy='12' rx='3.4' ry='10.4' transform='rotate(60 12 12)'/>"
        "<ellipse cx='12' cy='12' rx='3.4' ry='10.4' transform='rotate(-60 12 12)'/>"
        "<circle cx='12' cy='12' r='1.9' fill='black'/>"
        "<circle cx='21' cy='6.8' r='1.2' fill='black'/><circle cx='3' cy='6.8' r='1.2' fill='black'/>"
        "<circle cx='12' cy='22.4' r='1.2' fill='black'/></svg>"
    ),
    # Cart on a rail: overhead rail, hanger with spring, wheeled platform, ground line
    "rail_cart": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'>"
        "<path d='M2 4.5H19M13 4.5V7.5L11.2 8.7L14.8 10.3L11.2 11.9L13 12.8'/>"
        "<path d='M7 13.2H19'/><circle cx='9.4' cy='15.6' r='1.5'/><circle cx='16.6' cy='15.6' r='1.5'/>"
        "<path d='M2 20.5H22'/></svg>"
    ),
    # Cantilever beam fixed to a hatched wall
    "cantilever": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.4' stroke-linecap='round'><rect x='2' y='9.8' width='17' height='4.4' fill='black'/>"
        "<path d='M19 3V21M19 7L22.4 4M19 11L22.4 8M19 15L22.4 12M19 19L22.4 16M19 22.5L22.4 19.5'/></svg>"
    ),
    # Wavy heat lines rising above a heated surface
    "heat_surface": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><path d='M6.5 2.5C9.3 5 3.7 7.5 6.5 10S9.3 13.5 6.5 15.5M12 2.5C14.8 5 9.2 7.5 12 10S14.8 13.5 12 15.5M17.5 2.5C20.3 5 14.7 7.5 17.5 10S20.3 13.5 17.5 15.5M3.5 20.5H20.5'/></svg>"
    ),
    # Turbofan engine (side view): nacelle, fan, compressor/turbine stages, spinner and exhaust cone
    "turbofan": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.3' stroke-linecap='round' stroke-linejoin='round'>"
        "<path d='M2.5 4.2C7 4.2 8.5 7.4 12 7.4S17 6.6 21.8 3.6M2.5 19.8C7 19.8 8.5 16.6 12 16.6S17 17.4 21.8 20.4'/>"
        "<path d='M5 4.2V19.8' stroke-width='2.2'/><path d='M2 12L5 9.6V14.4Z' fill='black'/><path d='M17.4 10.2L21 12L17.4 13.8Z' fill='black'/>"
        "<path d='M5 12H17.5M8 9.6V14.4M10.4 9.2V14.8M13.4 9.4V14.6M15.6 9.8V14.2'/></svg>"
    ),
    # Rocket engine: turbopumps and feed lines, combustion chamber, bell nozzle with exhaust arrows
    "rocket_engine": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.4' stroke-linecap='round' stroke-linejoin='round'>"
        "<circle cx='5' cy='4.2' r='2.7'/><circle cx='19' cy='4.2' r='2.7'/>"
        "<circle cx='5' cy='10' r='0.9' stroke-width='1'/><circle cx='19' cy='10' r='0.9' stroke-width='1'/>"
        "<path d='M5 6.9V9.1M5 10.9V12.2H9.4V9.6M19 6.9V9.1M19 10.9V12.2H14.6V9.6'/>"
        "<path d='M8.6 9.6H15.4M8.6 9.6V13C8.6 14.4 10.6 14.6 10.6 16C10.6 19 7.7 19.4 7.6 22.4'/>"
        "<path d='M15.4 9.6V13C15.4 14.4 13.4 14.6 13.4 16C13.4 19 16.3 19.4 16.4 22.4'/></svg>"
    ),
    # Control-system summing junction: circled X with input, feedback (-) and output
    "summing_junction": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.4' stroke-linecap='round' stroke-linejoin='round'>"
        "<circle cx='12' cy='10.5' r='4.6'/><path d='M8.8 7.3L15.2 13.7M15.2 7.3L8.8 13.7'/>"
        "<path d='M1.5 10.5H7.4M5.7 8.9L7.4 10.5L5.7 12.1M16.6 10.5H22.5M20.8 8.9L22.5 10.5L20.8 12.1'/>"
        "<path d='M12 22.5V15.4M10.4 17.1L12 15.4L13.6 17.1'/>"
        "</svg>"
    ),
    # Flame silhouette with an inner flame cut out
    "flame": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='270 50 640 880'>"
        "<path fill-rule='evenodd' d='M611 65C480 110 470 230 475 262C482 345 460 420 420 459C395 405 360 380 327 378C345 405 340 440 328 470C312 512 296 550 291 600C284 650 290 690 291 695C305 790 370 870 493 915L692 909C900 850 930 640 835 413C830 480 805 525 780 532C775 440 735 370 705 330C690 310 678 298 665 288C600 235 590 140 611 65ZM602 421C520 450 518 530 520 540C525 600 505 640 488 657C470 622 448 610 432 608C445 630 440 650 430 670C415 710 405 760 410 795C418 855 450 890 493 915L692 909C790 850 780 700 737 630C733 665 720 695 703 700C700 650 680 600 655 568C646 558 640 555 633 552C590 515 590 460 602 421Z'/></svg>"
    ),
    # Viscous boundary layer: velocity profile (arrows grow away from the wall) over a hatched plate
    "boundary_layer": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.3' stroke-linecap='round' stroke-linejoin='round'>"
        "<path d='M4 5V20M4 17H9.0M7.3 15.8L9.0 17L7.3 18.2M4 13.5H14.0M12.3 12.3L14.0 13.5L12.3 14.7M4 10H18.0M16.3 8.8L18.0 10L16.3 11.2M4 6.5H20.5M18.8 5.3L20.5 6.5L18.8 7.7'/><path d='M4 20C7.5 19 10 15.5 14 13.5C17 11.8 19.5 9 20.5 6.5' stroke-width='1'/><path d='M2 21.2H22M4 21.2L2.6 22.8M8 21.2L6.6 22.8M12 21.2L10.6 22.8M16 21.2L14.6 22.8M20 21.2L18.6 22.8'/></svg>"
    ),
    # Mathematics course icons: function graph, series (sigma), vector field, matrix
    "function_curve": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'><path d='M3.5 3.5V20.5H21'/><path d='M5.5 16.5C9 16.5 9.5 6.5 13 6.5S17.5 13 20.5 8'/><circle cx='13' cy='6.5' r='1.1' fill='black' stroke='none'/></svg>"
    ),
    "sigma_series": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'><path d='M17.5 4.5H6.5L12.5 12L6.5 19.5H17.5'/></svg>"
    ),
    "vector_field": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'><path d='M3.4 7.6L7.6 3.4M5.6 3.9L7.6 3.4L7.1 5.4M9.0 5.5L15.0 5.5M13.2 4.5L15.0 5.5L13.2 6.5M16.4 3.4L20.6 7.6M20.1 5.6L20.6 7.6L18.6 7.1M5.5 15.0L5.5 9.0M4.5 10.8L5.5 9.0L6.5 10.8M18.5 9.0L18.5 15.0M19.6 13.2L18.5 15.0L17.4 13.2M7.6 20.6L3.4 16.4M3.9 18.4L3.4 16.4L5.4 16.9M15.0 18.5L9.0 18.5M10.8 19.6L9.0 18.5L10.8 17.4M20.6 16.4L16.4 20.6M18.4 20.1L16.4 20.6L16.9 18.6'/></svg>"
    ),
    "matrix_brackets": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'><path d='M8 4H5V20H8M16 4H19V20H16'/><circle cx='9.6' cy='8.5' r='1' fill='black' stroke='none'/><circle cx='12' cy='8.5' r='1' fill='black' stroke='none'/><circle cx='14.4' cy='8.5' r='1' fill='black' stroke='none'/><circle cx='9.6' cy='12' r='1' fill='black' stroke='none'/><circle cx='12' cy='12' r='1' fill='black' stroke='none'/><circle cx='14.4' cy='12' r='1' fill='black' stroke='none'/><circle cx='9.6' cy='15.5' r='1' fill='black' stroke='none'/><circle cx='12' cy='15.5' r='1' fill='black' stroke='none'/><circle cx='14.4' cy='15.5' r='1' fill='black' stroke='none'/></svg>"
    ),
    # Ordinary differential equations: slope field with a solution curve
    "slope_field": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-linecap='round' stroke-linejoin='round'>"
        "<path stroke-width='1.1' d='M4.2 3.5L5.8 6.5M8.6 3.7L10.8 6.3M12.8 4.1L15.8 5.9M17.3 5.0L20.7 5.0M3.9 8.4L6.1 11.0M8.2 8.8L11.2 10.6M12.6 9.7L16.0 9.7M17.5 10.6L20.5 8.8M3.5 13.4L6.5 15.2M8.0 14.3L11.4 14.3M12.8 15.2L15.8 13.4M17.9 15.6L20.1 13.0M3.3 19.0L6.7 19.0M8.2 19.9L11.2 18.1M13.2 20.3L15.4 17.7M18.2 20.5L19.8 17.5'/><path stroke-width='2' d='M3 5C5.5 14 9 16.5 12.5 13.5S19 6.5 21.5 4.5'/></svg>"
    ),
    # Partial differential equations: the partial-derivative sign
    "partial_derivative": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><path d='M8 5.5C9.6 3.6 14.2 3.4 15.8 7.6C17.4 11.8 16.4 17.2 12.2 19.7C8.6 21.7 6.4 17.8 8.4 14.8C10 12.4 13.4 12 15.8 13.2'/></svg>"
    ),
    # Multivariable calculus: a potato-chip (saddle) surface with a tilted normal vector
    "surface_normal": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'>"
        "<path d='M2.6 14.6Q5 8 12 6.6Q15.2 11.2 21.4 12.2Q20.4 19 12.8 20.2Q8.4 15.2 2.6 14.6Z'/><path stroke-width='1' d='M6.2 11.2Q11.5 15.2 17.2 15.6'/><path d='M12.4 12.8L19.8 3.4M17.1 4.6L19.8 3.4L19.3 6.4'/><circle cx='12.4' cy='12.8' r='1.1' fill='black' stroke='none'/></svg>"
    ),
    # Courses menu icon: graduation cap
    "course_cap": (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
        "stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'>"
        "<path d='M12 4L22 9L12 14L2 9Z'/><path d='M6 11.4V16C6 17.8 8.7 19.5 12 19.5S18 17.8 18 16V11.4'/>"
        "<path d='M22 9V15'/><circle cx='22' cy='16.2' r='1' fill='black' stroke='none'/></svg>"
    ),
}

_MATERIAL = {
    "book": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><rect x='5' y='3.5' width='14' height='17' rx='2'/><path d='M9 3.5V20.5M12 8H16'/></svg>",
    "thermostat": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><path d='M10 14.2V5a2 2 0 0 1 4 0v9.2a4 4 0 1 1-4 0Z'/><circle cx='12' cy='17.2' r='1.4' fill='black' stroke='none'/><path d='M12 8V16'/></svg>",
    "piano": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><rect x='3' y='5' width='18' height='14' rx='2'/><path d='M9 5V19M15 5V19'/><path d='M7.5 5V12M12 5V12M16.5 5V12' stroke-width='3.2'/></svg>",
    "flight": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'><path d='M21 15.5V13.8L13.5 9.2V4.5a1.5 1.5 0 0 0-3 0V9.2L3 13.8V15.5L10.5 13.3V18L8.5 19.5V21L12 20L15.5 21V19.5L13.5 18V13.3Z'/></svg>",
}


def _draw(body, width=1.6):
    return ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
            f"stroke-width='{width}' stroke-linecap='round' stroke-linejoin='round'>{body}</svg>")


_D = "fill='black' stroke='none'"
# More drawings, one line each (a tuple gives its own stroke width)
_MORE = {
    # aerospace
    "orbit_transfer": f"<circle cx='12' cy='12' r='2.2' {_D}/><circle cx='12' cy='12' r='5'/><circle cx='12' cy='12' r='9.5' stroke-dasharray='2 2.2'/><ellipse cx='14.25' cy='12' rx='7.25' ry='6.8'/><circle cx='21.5' cy='12' r='1.4' {_D}/>",
    "satellite": "<rect x='9.5' y='9.5' width='5' height='5'/><path d='M9.5 12H7M14.5 12H17M12 9.5V6.5M9.6 4.6A3.4 3.4 0 0 1 14.4 4.6'/><rect x='2' y='9' width='5' height='6'/><rect x='17' y='9' width='5' height='6'/>",
    "rocket": "<path d='M12 2.5C15 5 16 9 15 14H9C8 9 9 5 12 2.5Z'/><circle cx='12' cy='8.5' r='1.6'/><path d='M9 11L6 15V17.5L9 15.5M15 11L18 15V17.5L15 15.5M10.5 17V20M13.5 17V20M12 17V22'/>",
    "helicopter": "<path d='M3 5H19M11 5V8'/><path d='M7 12C7 9.5 9 8 12 8H14C17 8 18 10 18 12.5C18 14.5 16.5 16 14 16H10C8 16 7 14.5 7 12Z'/><path d='M7 12H2.5L2 10M9.5 16L8.5 19H17'/>",
    "drone": "<rect x='9.5' y='9.5' width='5' height='5' rx='1'/><path d='M9.5 9.5L6.8 6.8M14.5 9.5L17.2 6.8M9.5 14.5L6.8 17.2M14.5 14.5L17.2 17.2'/><circle cx='5' cy='5' r='2.5'/><circle cx='19' cy='5' r='2.5'/><circle cx='5' cy='19' r='2.5'/><circle cx='19' cy='19' r='2.5'/>",
    "radar_dish": f"<path d='M5 6A10 10 0 0 0 18 19Z'/><path d='M11.5 12.5L16.5 7.5'/><circle cx='17.4' cy='6.6' r='1.2' {_D}/><path d='M8.5 16.5L6.5 21.5H14'/>",
    "gyroscope": f"<circle cx='12' cy='12' r='8'/><ellipse cx='12' cy='12' rx='8' ry='3'/><path d='M12 1.5V22.5'/><circle cx='12' cy='12' r='1.4' {_D}/>",
    "telescope": "<path d='M3 11L17 5L19 9.5L5 15.5Z'/><path d='M11 13L8 21M11 13L14 21M18.5 7.2L21.5 6'/>",
    # mathematics
    "integral": ("<path d='M15.5 4.5C14.5 3 12 3 11.5 6L11 18C10.5 21 8 21 7 19.5'/>", 1.9),
    "pi_symbol": ("<path d='M4.5 7.5C5.5 6 6.5 5.5 8 5.5H19.5M9 5.5C9 11 8.5 16 6.5 19M15 5.5V16.5C15 18.5 16.5 19 19 17.5'/>", 1.8),
    "infinity": ("<path d='M12 12C9.5 8.5 4 8 4 12S9.5 15.5 12 12S20 8 20 12S14.5 15.5 12 12Z'/>", 1.8),
    "geometry": "<path d='M12 3L20.5 18.5H3.5Z'/><circle cx='12' cy='13.3' r='5.2'/>",
    "protractor": "<path d='M2.5 18A9.5 9.5 0 0 1 21.5 18Z'/><path d='M12 18L17 10.5M12 18V15.5M5.5 14.5L7 15.3M18.5 14.5L17 15.3'/>",
    "percent": "<path d='M19 5L5 19'/><circle cx='7' cy='7' r='2.5'/><circle cx='17' cy='17' r='2.5'/>",
    "dice": f"<rect x='3' y='3' width='18' height='18' rx='3'/><circle cx='8' cy='8' r='1.4' {_D}/><circle cx='16' cy='8' r='1.4' {_D}/><circle cx='12' cy='12' r='1.4' {_D}/><circle cx='8' cy='16' r='1.4' {_D}/><circle cx='16' cy='16' r='1.4' {_D}/>",
    "bell_curve": "<path d='M2.5 20.5H21.5'/><path d='M3 19C7 19 8.5 5 12 5S17 19 21 19'/><path d='M12 5V20.5' stroke-dasharray='1.5 1.8'/>",
    "venn_sets": "<circle cx='9' cy='12' r='6'/><circle cx='15' cy='12' r='6'/>",
    "graph_network": f"<path d='M6 6L18 7M6 6L8 18M18 7L8 18M18 7L18 18M8 18L18 18'/><circle cx='6' cy='6' r='2' {_D}/><circle cx='18' cy='7' r='2' {_D}/><circle cx='8' cy='18' r='2' {_D}/><circle cx='18' cy='18' r='2' {_D}/>",
    "axes_3d": "<path d='M12 13V3M12 13L21 18M12 13L3 18M10.5 4.5L12 3L13.5 4.5M19 18.6L21 18L20.3 16.1M3.7 16.1L3 18L5 18.6'/>",
    "lambda": ("<path d='M6 20.5L11.5 10M5.5 3.5C8.5 3.5 9.5 5 11 8L17 20.5H19'/>", 1.8),
    # physics and astronomy
    "sine_wave": "<path d='M2.5 12H21.5' stroke-width='1'/><path d='M2.5 12C4.5 4 7 4 9 12S13.5 20 15.5 12S19.5 4 21.5 12'/>",
    "wave_packet": "<path d='M2 12H22' stroke-width='1'/><path d='M2 12C4 12 4.5 10.5 6 10.5S8 13.5 9.5 13.5S11 6 12 6S13.5 18 14.5 18S16.5 10.5 18 10.5S20 12 22 12'/>",
    "pendulum": f"<path d='M4 3H20M12 3L17 16'/><circle cx='17.8' cy='18' r='2.4' {_D}/><path d='M7 15.5A13 13 0 0 0 16 16.3' stroke-dasharray='1.5 1.8'/>",
    "spring_mass": "<path d='M2.5 3V21M2.5 12H5L6 9L8 15L10 9L12 15L13 12H14M2.5 21H22'/><rect x='14' y='8.5' width='7' height='7'/>",
    "magnet": "<path d='M5 3V12A7 7 0 0 0 19 12V3H15V12A3 3 0 0 1 9 12V3Z'/><path d='M5 6.5H9M15 6.5H19'/>",
    "prism": "<path d='M12 4L19.5 18H4.5Z'/><path d='M1.5 13L9 11.5M15 11L22.5 8M15.5 12L22.5 11.5M16 13L22.5 15'/>",
    "lens": "<path d='M12 3C14.5 7 14.5 17 12 21C9.5 17 9.5 7 12 3Z'/><path d='M2 9L12 12L22 15M2 15L12 12L22 9' stroke-width='1.1'/>",
    "lightbulb": "<path d='M9 17.5H15M10 21H14M9 17.5C9 14.5 6 13 6 9.5A6 6 0 0 1 18 9.5C18 13 15 14.5 15 17.5'/>",
    "radiation": f"<circle cx='12' cy='12' r='1.8' {_D}/><path d='M12 9.5L9 4.3A8 8 0 0 1 15 4.3Z' fill='black'/><path d='M12 9.5L9 4.3A8 8 0 0 1 15 4.3Z' fill='black' transform='rotate(120 12 12)'/><path d='M12 9.5L9 4.3A8 8 0 0 1 15 4.3Z' fill='black' transform='rotate(240 12 12)'/>",
    "sound_wave": ("<path d='M3 10V14M7 7V17M11 4V20M15 8V16M19 10.5V13.5'/>", 2),
    "star": "<path d='M12 2.8L14.7 8.9L21.3 9.5L16.3 13.9L17.8 20.4L12 17L6.2 20.4L7.7 13.9L2.7 9.5L9.3 8.9Z'/>",
    "crescent_moon": "<path d='M20 14.5A8.5 8.5 0 1 1 9.5 4A7 7 0 0 0 20 14.5Z'/>",
    "sun": "<circle cx='12' cy='12' r='4.5'/><path d='M12 2V4.5M12 19.5V22M2 12H4.5M19.5 12H22M4.9 4.9L6.7 6.7M17.3 17.3L19.1 19.1M4.9 19.1L6.7 17.3M17.3 6.7L19.1 4.9'/>",
    # chemistry and materials
    "flask": "<path d='M9 3H15M10 3V9L4.5 19A1.5 1.5 0 0 0 6 21H18A1.5 1.5 0 0 0 19.5 19L14 9V3M7 15H17'/>",
    "beaker": "<path d='M5 3H19M6.5 3V19A2 2 0 0 0 8.5 21H15.5A2 2 0 0 0 17.5 19V3M6.5 12H17.5M10 7H13M10 16H13'/>",
    "test_tubes": "<path d='M6 3V17A2.5 2.5 0 0 0 11 17V3M13 3V17A2.5 2.5 0 0 0 18 17V3M5 3H12M12 3H19M6 11H11M13 13H18'/>",
    "benzene": "<path d='M12 3L19.8 7.5V16.5L12 21L4.2 16.5V7.5Z'/><circle cx='12' cy='12' r='4.5'/>",
    "molecule": "<circle cx='7' cy='7' r='2.5'/><circle cx='17' cy='8' r='2.5'/><circle cx='11' cy='17' r='3'/><path d='M8 9.3L10 14M15.6 10.1L12.7 14.5M9.5 7.2L14.5 7.8'/>",
    "element_tile": "<rect x='3.5' y='3.5' width='17' height='17' rx='2'/><path d='M9 8V16M15 8V16M9 12H15'/>",
    "crystal_lattice": "<path d='M5 5H19V19H5ZM5 12H19M12 5V19' stroke-width='1.1'/>" + "".join(f"<circle cx='{x}' cy='{y}' r='1.6' {_D}/>" for y in (5, 12, 19) for x in (5, 12, 19)),
    # biology and medicine
    "dna": "<path d='M7 2C7 8 17 8 17 12S7 16 7 22M17 2C17 8 7 8 7 12S17 16 17 22'/><path d='M8.5 5H15.5M10 9.3H14M10 14.7H14M8.5 19H15.5' stroke-width='1.1'/>",
    "cell": f"<ellipse cx='12' cy='12' rx='9.5' ry='7.5'/><circle cx='10' cy='11' r='3'/><circle cx='10' cy='11' r='1' {_D}/><path d='M15 15.5C16 14.5 17 15.5 18 14.5M15.5 8C16.5 9 17.5 8 18 9'/>",
    "virus": f"<circle cx='12' cy='12' r='5'/><path d='M12 7V3.5M12 17V20.5M7 12H3.5M17 12H20.5M8.5 8.5L6 6M15.5 15.5L18 18M8.5 15.5L6 18M15.5 8.5L18 6'/><circle cx='10.5' cy='11' r='1' {_D}/><circle cx='13.5' cy='13.5' r='1' {_D}/>",
    "microscope": "<path d='M10 2.5H14V11H10ZM12 11V13.2M6 21H18M8.5 21V19M15 9.5A6 6 0 0 1 14 19'/><circle cx='12' cy='15' r='1.8'/>",
    "brain": "<path d='M12 4.5C10.5 3 7 3.5 6.5 6C4 6.5 3.5 9.5 5 11C3.5 12.5 4 15.5 6.5 16C7 18.5 10.5 19.5 12 18Z'/><path d='M12 4.5C13.5 3 17 3.5 17.5 6C20 6.5 20.5 9.5 19 11C20.5 12.5 20 15.5 17.5 16C17 18.5 13.5 19.5 12 18Z'/><path d='M12 4.5V21'/>",
    "heart_pulse": "<path d='M12 20.5C5 15.5 2.5 12 2.5 8.5A4.5 4.5 0 0 1 12 6A4.5 4.5 0 0 1 21.5 8.5C21.5 12 19 15.5 12 20.5Z'/><path d='M5 12H9L10.5 9L13 15L14.5 12H19'/>",
    "stethoscope": "<path d='M5 3H7M15 3H17M6 3V9A5 5 0 0 0 16 9V3M11 14V17A4 4 0 0 0 19 17V15'/><circle cx='19' cy='13' r='2'/>",
    "pill": "<rect x='3' y='8.5' width='18' height='7' rx='3.5' transform='rotate(-45 12 12)'/><path d='M9.5 9.5L14.5 14.5'/>",
    "leaf": "<path d='M4 20C4 10 10 4 20 4C20 14 14 20 4 20Z'/><path d='M4 20L14 10'/>",
    "tree": "<path d='M12 21.5V14M12 16L15 13.5'/><path d='M12 2.5C8 2.5 5.5 5.5 6 9C3.5 10.5 4.5 15 8 14.5H16C19.5 15 20.5 10.5 18 9C18.5 5.5 16 2.5 12 2.5Z'/>",
    "apple": "<path d='M12 7.5C9 5.5 4.5 6.5 4.5 11.5C4.5 16.5 8 21 10 21C11 21 11.3 20.5 12 20.5S13 21 14 21C16 21 19.5 16.5 19.5 11.5C19.5 6.5 15 5.5 12 7.5Z'/><path d='M12 7.5C12 5 13 3.5 15 2.5'/>",
    # computing and electrical
    "code_brackets": "<path d='M8 6L2.5 12L8 18M16 6L21.5 12L16 18M14 4L10 20'/>",
    "terminal": "<rect x='2.5' y='4' width='19' height='16' rx='2'/><path d='M6 9L9.5 12L6 15M12 15.5H17'/>",
    "chip": "<rect x='6' y='6' width='12' height='12' rx='1.5'/><rect x='9.5' y='9.5' width='5' height='5'/><path d='M9 2.5V6M12 2.5V6M15 2.5V6M9 18V21.5M12 18V21.5M15 18V21.5M2.5 9H6M2.5 12H6M2.5 15H6M18 9H21.5M18 12H21.5M18 15H21.5'/>",
    "neural_net": "<path d='M4 6L12 8M4 6L12 16M4 12L12 8M4 12L12 16M4 18L12 8M4 18L12 16M12 8L20 12M12 16L20 12' stroke-width='1'/>" + "".join(f"<circle cx='{x}' cy='{y}' r='1.8' {_D}/>" for x, y in ((4, 6), (4, 12), (4, 18), (12, 8), (12, 16), (20, 12))),
    "database": "<ellipse cx='12' cy='5.5' rx='7.5' ry='2.5'/><path d='M4.5 5.5V18.5C4.5 19.9 7.9 21 12 21S19.5 19.9 19.5 18.5V5.5M4.5 12C4.5 13.4 7.9 14.5 12 14.5S19.5 13.4 19.5 12'/>",
    "cloud": "<path d='M7 18H17.5A4.5 4.5 0 0 0 17.5 9A6 6 0 0 0 6 10A4 4 0 0 0 7 18Z'/>",
    "shield_check": "<path d='M12 2.5L20 5.5V11.5C20 16 16.5 19.8 12 21.5C7.5 19.8 4 16 4 11.5V5.5Z'/><path d='M8.5 12L11 14.5L15.5 9.5'/>",
    "logic_gate": "<path d='M7 5H12A7 7 0 0 1 12 19H7Z'/><path d='M2.5 9H7M2.5 15H7M19 12H22'/>",
    "resistor": "<path d='M2 12H6L7.5 8L10.5 16L13.5 8L16.5 16L18 12H22'/>",
    "lightning": "<path d='M13.5 2.5L5 13.5H11.5L10.5 21.5L19 10.5H12.5Z'/>",
    "battery": "<rect x='2.5' y='7' width='17' height='10' rx='2'/><path d='M21.5 10.5V13.5M7 12H11M9 10V14M13.5 12H16'/>",
    "antenna": f"<path d='M12 13V21M9 21H15M8.5 7.5A5 5 0 0 0 8.5 14.5M15.5 7.5A5 5 0 0 1 15.5 14.5M5.5 4.5A9 9 0 0 0 5.5 17.5M18.5 4.5A9 9 0 0 1 18.5 17.5'/><circle cx='12' cy='11' r='1.6' {_D}/>",
    "robot_arm": "<path d='M4 21H12M8 21V18M8.8 15.3L13.3 8.3M15.3 7.6L19 10.5L21.5 9M19 10.5L20 13'/><circle cx='8' cy='16.5' r='1.5'/><circle cx='14' cy='7' r='1.5'/>",
    # mechanical, civil and energy
    "gear": "<circle cx='12' cy='12' r='3'/><circle cx='12' cy='12' r='6.5'/><path d='M12 2.5V5.5M12 18.5V21.5M2.5 12H5.5M18.5 12H21.5M5.3 5.3L7.4 7.4M16.6 16.6L18.7 18.7M5.3 18.7L7.4 16.6M16.6 7.4L18.7 5.3' stroke-width='2.6'/>",
    "wrench": "<path d='M14.5 3.5A5 5 0 0 0 9.8 10.2L3.5 16.5A2.1 2.1 0 0 0 6.5 19.5L12.8 13.2A5 5 0 0 0 19.5 8.5L16.5 11.5L13.5 10.5L12.5 7.5L15.5 4.5Z'/>",
    "piston": "<path d='M6 3V21H18V3'/><rect x='6' y='10' width='12' height='3' fill='black'/><path d='M12 10V1.5M9 17C10 16 11 18 12 17S14 18 15 17'/>",
    "stress_strain": f"<path d='M3.5 2.5V20.5H21.5'/><path d='M3.5 20.5L8 9C9 7 10 6.5 12 6.5C15 6.5 17 8 20 11'/><circle cx='20' cy='11' r='1.1' {_D}/>",
    "truss_bridge": "<path d='M2 17H22M3 17L7 10H17L21 17M7 10L10 17L12 10L14 17L17 10'/>",
    "building": "<path d='M3 21H21M5 21V8L12 3L19 8V21M9 21V15H15V21M8.5 10.5H10M14 10.5H15.5'/>",
    "drafting_triangle": "<path d='M3 3V21H21Z'/><path d='M7 12V17H12Z'/><path d='M3 7H5M3 11H5M3 15H5' stroke-width='1.1'/>",
    "car": f"<path d='M3 16V12.5L5.5 7.5H18.5L21 12.5V16Z'/><path d='M3 12.5H21'/><circle cx='7' cy='17' r='2' {_D}/><circle cx='17' cy='17' r='2' {_D}/>",
    "ship": "<path d='M3 14H21L18 19H6Z'/><path d='M7 14V9H15L17 14M11 9V5.5M1.5 21.5C4 20.5 6 22 8.5 21S13 22 15.5 21S20 22 22.5 21'/>",
    "wind_turbine": "<path d='M12 10.4V21.5M9 21.5H15M12 7.6L13 2.5M13.2 9.8L18 12M10.8 9.8L6.5 13'/><circle cx='12' cy='9' r='1.4'/>",
    "water_drop": "<path d='M12 2.5C12 2.5 5 10 5 14.5A7 7 0 0 0 19 14.5C19 10 12 2.5 12 2.5Z'/><path d='M9 15A3 3 0 0 0 12 18'/>",
    "waves": "<path d='M2 8C4.5 6 7 6 9.5 8S14.5 10 17 8S21 6 22 6.5M2 13C4.5 11 7 11 9.5 13S14.5 15 17 13S21 11 22 11.5M2 18C4.5 16 7 16 9.5 18S14.5 20 17 18S21 16 22 16.5'/>",
    # earth and environment
    "globe": "<circle cx='12' cy='12' r='9.5'/><ellipse cx='12' cy='12' rx='4' ry='9.5'/><path d='M2.5 12H21.5M4 7H20M4 17H20' stroke-width='1.1'/>",
    "mountain": "<path d='M2 20L9 7L13 13.5L15.5 10L22 20Z'/><path d='M7.3 10L9 11.5L10.6 10'/>",
    "cloud_rain": "<path d='M7 15H17A4 4 0 0 0 17 7A5.5 5.5 0 0 0 6.5 8.5A3.3 3.3 0 0 0 7 15Z'/><path d='M8 18L7 21M12 18L11 21M16 18L15 21'/>",
    "compass_rose": "<circle cx='12' cy='12' r='9.5'/><path d='M12 4.5L14 12L12 19.5L10 12Z'/><path d='M12 4.5L14 12H10Z' fill='black'/>",
    "map_pin": "<path d='M12 21.5C12 21.5 19 14.5 19 9.5A7 7 0 0 0 5 9.5C5 14.5 12 21.5 12 21.5Z'/><circle cx='12' cy='9.5' r='2.5'/>",
    # business and economics
    "bar_chart": ("<path d='M3 21H21' stroke-width='1.6'/><path d='M6 20V13M10.5 20V8M15 20V11M19.5 20V4'/>", 2.6),
    "pie_chart": "<path d='M11 4A8.5 8.5 0 1 0 20 13H11Z'/><path d='M14 1.5A8 8 0 0 1 22.5 10H14Z'/>",
    "coins": "<ellipse cx='9' cy='7' rx='6' ry='2.5'/><path d='M3 7V11C3 12.4 5.7 13.5 9 13.5S15 12.4 15 11V7'/><ellipse cx='15' cy='14.5' rx='6' ry='2.5'/><path d='M9 14.5V18.5C9 19.9 11.7 21 15 21S21 19.9 21 18.5V14.5'/>",
    "calculator": "<rect x='5' y='2.5' width='14' height='19' rx='2'/><rect x='7.5' y='5' width='9' height='4'/><path d='M8.5 12.5H8.6M12 12.5H12.1M15.5 12.5H15.6M8.5 15.5H8.6M12 15.5H12.1M15.5 15.5H15.6M8.5 18.5H8.6M12 18.5H12.1M15.5 18.5H15.6' stroke-width='2.4'/>",
    "briefcase": "<rect x='2.5' y='7' width='19' height='13' rx='2'/><path d='M9 7V4.5H15V7M2.5 12.5H21.5'/>",
    "megaphone": "<path d='M3 10V14H6L15 19V5L6 10Z'/><path d='M6 14L7.5 20H10L9 15.5M18 9A4 4 0 0 1 18 15'/>",
    "scales": "<path d='M12 3V21M8 21H16M5 6H19M5 6L2.5 12.5H7.5ZM19 6L16.5 12.5H21.5Z'/>",
    # humanities, arts and society
    "open_book": "<path d='M12 6C9.5 4 6 3.8 2.5 4.5V19.5C6 18.8 9.5 19 12 21C14.5 19 18 18.8 21.5 19.5V4.5C18 3.8 14.5 4 12 6Z'/><path d='M12 6V21'/>",
    "quill": "<path d='M20.5 3.5C13 4 7.5 9 6 17L4 20.5M20.5 3.5C19.5 10 15 15 8 16M10 10.5L13.5 11'/>",
    "speech_bubbles": "<path d='M3 5.5A2 2 0 0 1 5 3.5H14A2 2 0 0 1 16 5.5V10.5A2 2 0 0 1 14 12.5H8L4.5 15.5V12.5A2 2 0 0 1 3 10.5Z'/><path d='M18.5 8H19A2 2 0 0 1 21 10V15A2 2 0 0 1 19 17H18.5V20L15 17H11A2 2 0 0 1 9 15V14.5'/>",
    "column": "<path d='M3 21H21M4 18.5H20M3.5 6.5L12 2.5L20.5 6.5ZM5 6.5V8.5H19V6.5'/><path d='M7 8.5V18.5M10.3 8.5V18.5M13.7 8.5V18.5M17 8.5V18.5' stroke-width='1.2'/>",
    "hourglass": "<path d='M6 2.5H18M6 21.5H18M7 2.5C7 8 12 9.5 12 12S7 16 7 21.5M17 2.5C17 8 12 9.5 12 12S17 16 17 21.5'/>",
    "question": f"<circle cx='12' cy='12' r='9.5'/><path d='M9 9A3 3 0 1 1 13 11.8C12.3 12.2 12 12.8 12 13.6V14.5'/><circle cx='12' cy='17.8' r='1.1' {_D}/>",
    "people": "<circle cx='9' cy='8' r='3.5'/><path d='M2.5 20C2.5 15.5 5.5 13.5 9 13.5S15.5 15.5 15.5 20'/><circle cx='17' cy='8.5' r='2.7'/><path d='M17 13.5C19.8 13.5 21.5 15.5 21.5 19'/>",
    "palette": "<path d='M12 3C6.5 3 2.5 7 2.5 12C2.5 17 6.5 21 11.5 21C13 21 13.5 20 13 18.8C12.4 17.4 13.2 16 14.8 16H17C19.5 16 21.5 14 21.5 11.5C21.5 6.8 17.2 3 12 3Z'/>" + "".join(f"<circle cx='{x}' cy='{y}' r='1.3' {_D}/>" for x, y in ((7.5, 11.5), (9.5, 7), (14.5, 7), (17.5, 10.5))),
    "music_note": f"<path d='M9 18V5.5L20 3.5V16'/><circle cx='6.5' cy='18' r='2.5' {_D}/><circle cx='17.5' cy='16' r='2.5' {_D}/>",
    "camera": "<path d='M3 8A2 2 0 0 1 5 6H7.5L9 3.5H15L16.5 6H19A2 2 0 0 1 21 8V18A2 2 0 0 1 19 20H5A2 2 0 0 1 3 18Z'/><circle cx='12' cy='13' r='4'/>",
    "trophy": "<path d='M7 3.5H17V9A5 5 0 0 1 7 9Z'/><path d='M7 5.5H4V7.5A3 3 0 0 0 7 10.5M17 5.5H20V7.5A3 3 0 0 1 17 10.5M12 14V18M9 18H15V21H9ZM7.5 21H16.5'/>",
}
for _name, _body in _MORE.items():
    _SVG[_name] = _draw(*_body) if isinstance(_body, tuple) else _draw(_body)

# The icons a student can choose for a course, by field (the Choose Icon window shows them in this order)
FIELDS = [
    ("Aerospace", ["orbit_transfer", "orbit_planet", "satellite", "rocket", "rocket_engine", "turbofan", "airfoil_lift", "flight", "helicopter", "drone", "radar_dish", "gyroscope", "telescope", "ion_rings"]),
    ("Fluids and Heat", ["flow_cylinder", "boundary_layer", "venturi", "heat_arrows", "heat_surface", "thermostat", "flame", "steam_engine", "waves", "water_drop"]),
    ("Mechanics and Structures", ["cantilever", "rail_cart", "spring_mass", "pendulum", "stress_strain", "truss_bridge", "gear", "piston", "wrench", "drafting_triangle", "building", "car", "ship", "wind_turbine"]),
    ("Mathematics", ["function_curve", "integral", "sigma_series", "pi_symbol", "infinity", "partial_derivative", "slope_field", "surface_normal", "vector_field", "matrix_brackets", "axes_3d", "geometry", "protractor", "percent", "dice", "bell_curve", "venn_sets", "graph_network", "lambda"]),
    ("Physics and Astronomy", ["atom", "spin_electron", "sine_wave", "wave_packet", "magnet", "lightbulb", "prism", "lens", "radiation", "sound_wave", "star", "crescent_moon", "sun"]),
    ("Chemistry and Materials", ["flask", "beaker", "test_tubes", "benzene", "molecule", "element_tile", "crystal_lattice"]),
    ("Biology and Medicine", ["dna", "cell", "virus", "microscope", "brain", "anatomy_body", "heart_pulse", "stethoscope", "pill", "leaf", "tree", "apple"]),
    ("Computing and Electrical", ["code_brackets", "terminal", "chip", "neural_net", "database", "cloud", "shield_check", "logic_gate", "resistor", "summing_junction", "lightning", "battery", "antenna", "robot_arm"]),
    ("Earth and Environment", ["globe", "mountain", "cloud_rain", "compass_rose", "map_pin"]),
    ("Business and Economics", ["supply_demand", "macro_globe", "bar_chart", "pie_chart", "coins", "calculator", "briefcase", "megaphone", "scales"]),
    ("Humanities, Arts and Society", ["open_book", "book", "quill", "speech_bubbles", "column", "hourglass", "question", "people", "palette", "music_note", "piano", "camera", "trophy", "course_cap"]),
]


def value(name):
    """What a course keeps for an icon name of FIELDS (the four Material drawings keep their old form)."""
    return f":material/{name}:" if name in _MATERIAL else f"svg:{name}"


def label(name):
    """'orbit_transfer' -> 'orbit transfer' (the hover text of the icon in the chooser)."""
    return name.replace("_", " ").replace("3d", "3D")


# Words of a course's name, number or category and the icon they suggest (the first that matches)
_SUGGEST = [
    (r"orbit|astrodynamic|celestial|spaceflight", "orbit_transfer"), (r"propulsion|rocket", "rocket_engine"), (r"jet engine|gas turbine|turbomach", "turbofan"),
    (r"aerodynamic|airfoil|wing\b", "airfoil_lift"), (r"satellite|spacecraft|space\b", "satellite"), (r"helicopter|rotorcraft", "helicopter"), (r"drone|\buav|unmanned", "drone"),
    (r"radar|antenna|electromagnet", "antenna"), (r"plasma|electric propulsion", "ion_rings"), (r"guidance|navigation|inertial", "gyroscope"), (r"flight|aircraft|aviation|aero", "flight"),
    (r"boundary layer|viscous", "boundary_layer"), (r"fluid|hydraulic|flow\b", "flow_cylinder"), (r"combustion|fire", "flame"), (r"heat|thermal|thermo", "heat_surface"),
    (r"control|feedback|system dynamics", "summing_junction"), (r"structur|solid mechanic|beam", "cantilever"), (r"material|metallurg", "crystal_lattice"),
    (r"vibration|oscillat", "spring_mass"), (r"robot", "robot_arm"), (r"dynamics|kinematic", "pendulum"), (r"statics|mechanic", "gear"), (r"design|drafting|\bcad\b", "drafting_triangle"),
    (r"civil|bridge|construction", "truss_bridge"), (r"architect", "building"), (r"automotive|vehicle", "car"), (r"naval|marine|ocean", "ship"), (r"wind|renewable|energy", "wind_turbine"),
    (r"partial differential|\bpde", "partial_derivative"), (r"differential equation|\bode", "slope_field"), (r"multivariable|vector calculus", "surface_normal"),
    (r"calculus|analysis", "function_curve"), (r"linear algebra|matri", "matrix_brackets"), (r"statistic|probabil", "bell_curve"), (r"discrete|graph theory|combinator", "graph_network"),
    (r"geometr|trigonometr", "geometry"), (r"logic|set theory", "venn_sets"), (r"algebra|math", "pi_symbol"),
    (r"quantum", "wave_packet"), (r"optic|photon", "prism"), (r"nuclear|radiation", "radiation"), (r"atom|particle", "atom"), (r"acoustic|sound", "sound_wave"), (r"astronom|astrophys|cosmolog", "star"),
    (r"electr|circuit", "resistor"), (r"signal|wave", "sine_wave"), (r"physics", "atom"),
    (r"organic chem", "benzene"), (r"chem", "flask"), (r"genetic|genom", "dna"), (r"cell\b|cellular|molecular bio", "cell"), (r"microbio|virolog|immun", "virus"), (r"neuro|psycholog|cognitive", "brain"),
    (r"anatomy|physiolog", "anatomy_body"), (r"pharma", "pill"), (r"nurs|medic|health|clinical", "heart_pulse"), (r"nutrition|food", "apple"), (r"ecolog|botan|plant|forest", "leaf"), (r"bio", "microscope"),
    (r"machine learning|deep learning|neural|artificial intelligence|\bai\b", "neural_net"), (r"database|data management", "database"), (r"security|cyber", "shield_check"),
    (r"cloud|distributed", "cloud"), (r"digital logic|computer architect|hardware", "chip"), (r"program|software|comput|coding|\bcs\b", "code_brackets"),
    (r"geolog|earth", "mountain"), (r"climate|weather|atmospher|meteorolog", "cloud_rain"), (r"geograph", "compass_rose"), (r"environment", "tree"),
    (r"macro", "macro_globe"), (r"econ", "supply_demand"), (r"account", "calculator"), (r"financ|bank", "coins"), (r"marketing", "megaphone"), (r"business|management", "briefcase"), (r"\blaw\b|legal", "scales"),
    (r"literature|writing|english|poetry", "quill"), (r"language|linguist|spanish|french|german|chinese|japanese", "speech_bubbles"), (r"history|classic", "column"), (r"philosoph|ethic", "question"),
    (r"sociolog|anthropolog|social", "people"), (r"piano", "piano"), (r"music", "music_note"), (r"\bart\b|\barts\b|paint|drawing", "palette"), (r"film|photograph", "camera"), (r"sport|physical education", "trophy"),
]


def suggest(*texts):
    """The icon (as a course keeps it) that fits a course's name, number or category, or None."""
    import re
    text = " ".join(t for t in texts if t).lower()
    for pattern, name in _SUGGEST:
        if re.search(pattern, text):
            return value(name)
    return None



def svg_text(icon):
    """The drawing of a course icon as SVG text, or None when it is not known; a Material name that has no drawing here is shown as a book."""
    icon = icon or ":material/book:"
    if icon.startswith("svg:"):
        return _SVG.get(icon[4:])
    if icon.startswith(":material/"):
        return _MATERIAL.get(icon.strip(":").split("/")[-1], _MATERIAL["book"])
    return None
