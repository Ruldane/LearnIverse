/** A nickname can hold `$&`, which means something else to `replace`. */
export const withChild = (sentence: string, child: string) =>
  sentence.replaceAll('{child}', () => child)
