#include <cmath>
#include <cstdint>
#include <cstring>
#include <type_traits>
#include <iostream>
#include <iomanip>
template<class T, class U> struct Probe { using CppType=T; using UnsignedCppType=U;
    static UnsignedCppType encode_float(CppType value) {
        return sortable_float_bits(float_to_int_bits(value));
    }
    static UnsignedCppType float_to_int_bits(CppType value) {
        if (std::isnan(value)) {
            if constexpr (std::is_same_v<CppType, float>) {
                return 0x7FC00000U;
            } else {
                return 0x7FF8000000000000ULL;
            }
        }

        UnsignedCppType result;
        std::memcpy(&result, &value, sizeof(CppType));
        return result;
    }
    static UnsignedCppType sortable_float_bits(UnsignedCppType bits) {
        constexpr int32_t shift = sizeof(UnsignedCppType) * 8 - 1;
        constexpr UnsignedCppType sign_bit = static_cast<UnsignedCppType>(1) << shift;
        if ((bits & sign_bit) != 0) {
            return bits ^ (sign_bit - 1);
        } else {
            return bits;
        }
    }
};
template<class T, class U> void run(const char* name) {
 T n=-T(0), p=T(0); constexpr U sign=U(1) << (sizeof(U)*8-1);
 U a=Probe<T,U>::encode_float(n)^sign, b=Probe<T,U>::encode_float(p)^sign;
 std::cout << name << " native_equal=" << (n==p) << " negative_key=" << std::hex
 << a << " positive_key=" << b << std::dec << " keys_differ=" << (a!=b) << "\n";
}
int main(){run<float,uint32_t>("FLOAT");run<double,uint64_t>("DOUBLE");}
