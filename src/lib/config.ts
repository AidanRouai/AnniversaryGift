import real from "../../wrapped.config";
import example from "../../wrapped.config.example";

/** WRAPPED_DEMO=1 builds with the fake example text instead of your private config. */
export default process.env.WRAPPED_DEMO ? example : real;
