// The Go program for the speed comparison: `b64 encode` or `b64 decode` reads standard
// input and writes the result, like the Rattle cli. It uses Go's own encoding/base64,
// in strict mode, so non-zero fill bits are refused as in the rule.
package main

import (
	"encoding/base64"
	"io"
	"os"
)

func main() {
	if len(os.Args) != 2 || (os.Args[1] != "encode" && os.Args[1] != "decode") {
		os.Stderr.WriteString("usage: b64 encode|decode < input > output\n")
		os.Exit(2)
	}
	input, err := io.ReadAll(os.Stdin)
	if err != nil {
		os.Exit(3)
	}
	if os.Args[1] == "encode" {
		os.Stdout.Write([]byte(base64.StdEncoding.EncodeToString(input)))
		return
	}
	out, err := base64.StdEncoding.Strict().DecodeString(string(input))
	if err != nil {
		os.Stderr.WriteString("invalid\n")
		os.Exit(1)
	}
	os.Stdout.Write(out)
}
