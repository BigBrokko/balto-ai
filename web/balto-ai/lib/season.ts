import { useSyncExternalStore } from "react";

export function isChristmas(date: Date) {
  const month = date.getMonth();
  return month === 11 || (month === 0 && date.getDate() === 1);
}

const subscribe = () => () => {};

export function useChristmas() {
  return useSyncExternalStore(
    subscribe,
    () => isChristmas(new Date()),
    () => false,
  );
}
