import { mockErrorRecords } from "@/data/mock/errorRecords";
export const errorBookService = { async list() { return [...mockErrorRecords]; } };
