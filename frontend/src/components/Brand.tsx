import { Link } from 'react-router-dom'

export function Brand() {
  return <Link to="/" className="brand" aria-label="ACTOVYN home">
    <img src="/assets/branding/mark.svg" width="33" height="33" alt="" />
    <span>ACTOVYN</span>
  </Link>
}
